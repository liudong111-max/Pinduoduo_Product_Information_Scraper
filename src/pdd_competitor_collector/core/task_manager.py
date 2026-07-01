from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
import random
import re
import threading
import time
from pathlib import Path
from typing import Any, Callable

from .browser_manager import BrowserManager
from .excel_writer import ExcelWriter
from .extractor import extract_product_data
from .folder_manager import FolderManager
from .image_downloader import ImageDownloader
from .image_stitcher import ImageStitcher
from .rank_extractor import extract_rank_items, is_rank_list_url
from .storage import TaskStorage


URL_PATTERN = re.compile(r"https?://[^\s\t\r\n]+")


TASK_STATUSES = [
    "等待采集",
    "正在打开页面",
    "正在提取数据",
    "正在下载主图",
    "正在下载副图",
    "正在下载详情图",
    "正在生成详情页长图",
    "正在关联批次 Excel",
    "正在写入 Excel",
    "采集完成",
    "采集失败",
    "需要登录",
    "需要人工验证",
    "已暂停",
    "已停止",
]


class TaskManager:
    def __init__(
        self,
        config: dict[str, Any],
        mapping: dict[str, Any],
        project_root: Path,
        logger,
        on_task_update: Callable[[int, dict[str, Any]], None] | None = None,
        on_batch_created: Callable[[str], None] | None = None,
    ):
        self.config = config
        self.mapping = mapping
        self.project_root = project_root
        self.logger = logger
        self.on_task_update = on_task_update
        self.on_batch_created = on_batch_created
        self.pause_requested = False
        self.stop_requested = False
        self.tasks: list[dict[str, Any]] = []
        self.batch_dir: Path | None = None
        self.batch_excel_path = ""
        self.excel_lock = threading.Lock()
        self.task_lock = threading.Lock()
        self.browser = BrowserManager(self._resolve_path(config["browser_user_data_dir"]), logger, config)
        self.storage = TaskStorage(project_root / "data" / "tasks.db")

    def parse_links(self, text: str) -> list[str]:
        seen: set[str] = set()
        links: list[str] = []
        normalized_text = re.sub(r"(?=https?://)", "\n", text or "")
        for match in URL_PATTERN.findall(normalized_text):
            url = match.strip().strip("锛?锛?銆?")
            if "yangkeduo.com" not in url and "pinduoduo.com" not in url:
                continue
            if url not in seen:
                seen.add(url)
                links.append(url)
        return links

    def expand_rank_links(self, links: list[str], top_count: int | None = None) -> list[dict[str, Any]]:
        top_count = int(top_count or self.config.get("rank_top_count", 4) or 4)
        top_count = max(1, min(top_count, 5))
        targets: list[dict[str, Any]] = []
        for url in links:
            if not is_rank_list_url(url):
                targets.append({"url": url, "source": "manual"})
                continue
            page = None
            try:
                self.logger.info(f"正在解析榜单链接，提取前 {top_count} 名：{url}")
                page = self.browser.open_product_page(url)
                required, reason = self.browser.detect_manual_action_required(page)
                if required:
                    raise ManualActionRequired(reason, "需要人工验证")
                rank_items = extract_rank_items(page, top_count)
                targets.extend(rank_items)
                self.logger.info(f"榜单解析完成：提取到 {len(rank_items)} 个商品链接。")
            finally:
                if page:
                    try:
                        page.close()
                    except Exception:
                        pass
        return self._dedupe_targets(targets)

    def request_pause(self) -> None:
        self.pause_requested = True

    def resume(self) -> None:
        self.pause_requested = False

    def request_stop(self) -> None:
        self.stop_requested = True

    def open_login_browser(self) -> None:
        self.browser.open_login_browser()

    def check_login_status(self, use_existing_login_page: bool = False) -> tuple[bool, str]:
        return self.browser.check_login_status(use_existing_login_page)

    def close_browser(self) -> None:
        self.browser.close()

    def run(self, links: list[str] | list[dict[str, Any]], competitor_name: str) -> list[dict[str, Any]]:
        self.stop_requested = False
        self.pause_requested = False
        self._validate_config()
        output_dir = self._resolve_path(self.config["output_dir"])
        folder_manager = FolderManager(output_dir)
        self.batch_dir = folder_manager.create_batch_folder(competitor_name)
        batch_files = folder_manager.create_batch_asset_folders(self.batch_dir)
        template_path = self._resolve_path(self.config["excel_template_path"])
        excel_writer = ExcelWriter(self.mapping, self.logger)
        self.batch_excel_path = excel_writer.copy_template_for_batch(
            template_path,
            Path(batch_files["excel_folder"]),
            competitor_name,
        )
        if self.on_batch_created:
            self.on_batch_created(str(self.batch_dir))
        self.logger.info(f"创建批次目录：{self.batch_dir}")
        self.logger.info(f"Excel 模板已复制，当前批次只生成一个表：{self.batch_excel_path}")

        targets = self._normalize_targets(links)
        self.tasks = [
            {
                "index": idx,
                "url": target["url"],
                "status": "等待采集",
                "error_reason": "",
                "product_data": {},
                "product_files": {},
                "source_meta": target,
            }
            for idx, target in enumerate(targets, start=1)
        ]
        for i, task in enumerate(self.tasks):
            self._update_task(i, task)

        max_workers = min(len(self.tasks), int(self.config.get("max_concurrent_tasks", 3) or 3))
        max_workers = max(1, max_workers)
        self.logger.info(f"并发采集已启动：{max_workers} 个并发任务。")
        if max_workers == 1:
            for i, task in enumerate(self.tasks):
                self._run_one_task(i, task, folder_manager)
                if not self.stop_requested:
                    self._delay_between_tasks()
        else:
            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                futures = [
                    executor.submit(self._run_one_task, i, task, folder_manager)
                    for i, task in enumerate(self.tasks)
                ]
                for future in as_completed(futures):
                    future.result()

        return self.tasks

    def _run_one_task(self, row_index: int, task: dict[str, Any], folder_manager: FolderManager) -> None:
        if self.stop_requested:
            task["status"] = "已停止"
            self._update_task(row_index, task)
            return
        self._wait_if_paused(row_index, task)
        task_browser = BrowserManager(self._resolve_path(self.config["browser_user_data_dir"]), self.logger, self.config)
        try:
            self._collect_one(row_index, task, folder_manager, task_browser)
        except ManualActionRequired as exc:
            task["status"] = exc.status
            task["error_reason"] = str(exc)
            self._update_task(row_index, task)
            self.logger.info(str(exc))
        except Exception as exc:
            self._fail_task(row_index, task, exc)
        finally:
            try:
                task_browser.close()
            except Exception:
                pass

    def _collect_one(
        self,
        row_index: int,
        task: dict[str, Any],
        folder_manager: FolderManager,
        browser_manager: BrowserManager | None = None,
    ) -> None:
        template_path = self._resolve_path(self.config["excel_template_path"])
        if not template_path.exists():
            raise FileNotFoundError("Excel 模板路径不存在。")

        task["status"] = "正在打开页面"
        self._update_task(row_index, task)
        self.logger.info(f"正在采集第 {task['index']} 个商品：{task['url']}")
        browser = browser_manager or self.browser
        page = browser.open_product_page(task["url"])
        try:
            required, reason = browser.detect_manual_action_required(page)
            if required:
                raise ManualActionRequired(reason, "需要人工验证")

            task["status"] = "正在提取数据"
            self._update_task(row_index, task)
            product_data = extract_product_data(page, task["url"])
            product_data["url"] = task["url"]
            product_data["status"] = "正在提取数据"
            source_meta = task.get("source_meta", {})
            product_data["daily_sales_text"] = source_meta.get("daily_sales_text", "")
            product_data["rank"] = source_meta.get("rank", "")
            product_data["rank_list_title"] = source_meta.get("rank_list_title", "")
            task["product_data"] = product_data

            product_files = folder_manager.create_product_folders(
                self.batch_dir,
                task["index"],
                product_data["title"],
                product_data["product_id"],
            )
            task["product_files"] = product_files

            excel_path = self.batch_excel_path
            product_files["excel_path"] = excel_path

            downloader = ImageDownloader(int(self.config.get("max_retry", 2)), self.logger)
            task["status"] = "正在下载主图"
            self._update_task(row_index, task)
            task["status"] = "正在下载副图"
            self._update_task(row_index, task)
            task["status"] = "正在下载详情图"
            self._update_task(row_index, task)
            downloader.download_product_images(product_data, product_files)

            task["status"] = "正在生成详情页长图"
            self._update_task(row_index, task)
            stitcher = ImageStitcher(int(self.config.get("image_quality", 90)), self.logger)
            product_files["detail_long_image_path"] = stitcher.stitch_detail_images(
                Path(product_files["detail_image_folder"]),
                product_files.get("file_prefix", ""),
            )

            task["status"] = "正在写入 Excel"
            self._update_task(row_index, task)
            excel_writer = ExcelWriter(self.mapping, self.logger)
            with self.excel_lock:
                excel_writer.write_batch_product_row(Path(excel_path), product_data, product_files, task["index"])

            product_data["status"] = "采集完成"
            task["status"] = "采集完成"
            self._update_task(row_index, task)
        finally:
            try:
                page.close()
            except Exception:
                pass

    def _fail_task(self, row_index: int, task: dict[str, Any], exc: Exception) -> None:
        reason = str(exc)
        task["status"] = "采集失败"
        task["error_reason"] = reason
        task.setdefault("product_data", {})["error_reason"] = reason
        self._update_task(row_index, task)
        self.logger.error(f"商品采集失败：{task.get('url')}，原因：{reason}")

    def _update_task(self, row_index: int, task: dict[str, Any]) -> None:
        with self.task_lock:
            product_data = task.get("product_data", {})
            product_files = task.get("product_files", {})
            payload = {
                "status": task.get("status", ""),
                "title": product_data.get("title", ""),
                "shop_name": product_data.get("shop_name", ""),
                "price": product_data.get("price", ""),
                "error_reason": task.get("error_reason", ""),
                "product_folder": product_files.get("product_folder", ""),
                "excel_path": product_files.get("excel_path", ""),
            }
            if self.batch_dir:
                self.storage.upsert_task(str(self.batch_dir), task["url"], payload)
            if self.on_task_update:
                self.on_task_update(row_index, task)

    def _wait_if_paused(self, row_index: int, task: dict[str, Any]) -> None:
        if self.pause_requested:
            task["status"] = "已暂停"
            self._update_task(row_index, task)
            self.logger.info("任务已暂停，等待用户点击继续。")
        while self.pause_requested and not self.stop_requested:
            time.sleep(0.3)

    def _delay_between_tasks(self) -> None:
        low = int(self.config.get("request_delay_min", 5))
        high = int(self.config.get("request_delay_max", 15))
        delay = random.randint(min(low, high), max(low, high))
        self.logger.info(f"等待 {delay} 秒后继续下一个任务。")
        for _ in range(delay * 10):
            if self.stop_requested or self.pause_requested:
                break
            time.sleep(0.1)

    def _validate_config(self) -> None:
        if not self.config.get("excel_template_path"):
            raise ValueError("请先选择公司 Excel 模板。")
        if not self._resolve_path(self.config["excel_template_path"]).exists():
            raise FileNotFoundError("Excel 模板路径不存在。")
        output_dir = self._resolve_path(self.config["output_dir"])
        output_dir.mkdir(parents=True, exist_ok=True)

    def _normalize_targets(self, links: list[str] | list[dict[str, Any]]) -> list[dict[str, Any]]:
        targets: list[dict[str, Any]] = []
        for item in links:
            if isinstance(item, dict):
                url = str(item.get("url", "")).strip()
                if url:
                    target = item.copy()
                    target["url"] = url
                    targets.append(target)
            else:
                url = str(item).strip()
                if url:
                    targets.append({"url": url, "source": "manual"})
        return self._dedupe_targets(targets)

    def _dedupe_targets(self, targets: list[dict[str, Any]]) -> list[dict[str, Any]]:
        seen: set[str] = set()
        deduped: list[dict[str, Any]] = []
        for target in targets:
            url = str(target.get("url", "")).strip()
            if not url or url in seen:
                continue
            seen.add(url)
            deduped.append(target)
        return deduped

    def _resolve_path(self, path_text: str) -> Path:
        path = Path(path_text)
        if not path.is_absolute():
            path = self.project_root / path
        return path


class ManualActionRequired(Exception):
    def __init__(self, message: str, status: str):
        super().__init__(message)
        self.status = status
