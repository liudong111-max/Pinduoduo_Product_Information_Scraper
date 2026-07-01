from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path
from typing import Any

from openpyxl import Workbook, load_workbook
from openpyxl.cell.cell import MergedCell
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment
from openpyxl.utils.cell import coordinate_to_tuple

from .folder_manager import sanitize_filename


class ExcelWriter:
    def __init__(self, mapping: dict[str, Any], logger=None):
        self.mapping = mapping
        self.logger = logger

    def copy_template_for_product(self, template_path: Path, excel_folder: Path, title: str, product_id: str) -> str:
        excel_folder.mkdir(parents=True, exist_ok=True)
        safe_title = sanitize_filename(title, 45)
        safe_id = sanitize_filename(product_id or "unknown", 24)
        target = excel_folder / f"竞品信息_{safe_title}_{safe_id}.xlsx"
        shutil.copy2(template_path, target)
        return str(target)

    def copy_template_for_batch(self, template_path: Path, excel_folder: Path, competitor_name: str) -> str:
        excel_folder.mkdir(parents=True, exist_ok=True)
        safe_name = sanitize_filename(competitor_name or "竞品信息", 80)
        target = excel_folder / f"{safe_name}.xlsx"
        shutil.copy2(template_path, target)
        return str(target)

    def write_batch_product_row(self, excel_path: Path, product_data: dict, product_files: dict, index: int) -> None:
        wb = load_workbook(excel_path)
        ws = wb.active
        row = 3 + (index - 1) * 9

        self._set_cell_value(ws, f"A{row}", product_data.get("shop_name", ""), "店铺名字")
        link_cell = self._set_cell_value(ws, f"B{row}", product_data.get("url", ""), "链接")
        if product_data.get("url"):
            ws[link_cell].hyperlink = product_data["url"]
            ws[link_cell].style = "Hyperlink"
        self._insert_main_image(ws, f"C{row}", product_files.get("main_image_path", ""))
        self._set_cell_value(ws, f"E{row}", self._format_sku_prices(product_data.get("sku_list", [])), "sku价格")
        self._set_cell_value(ws, f"F{row}", product_data.get("daily_sales_text", ""), "日销")
        self._set_cell_value(ws, f"I{row}", product_data.get("title", ""), "商品标题")
        if index in (1, 2):
            title_summary_cell = f"B{58 + index}"
            self._set_cell_value(ws, title_summary_cell, product_data.get("title", ""), f"第{index}名标题")

        for cell_ref in (f"A{row}", f"B{row}", f"E{row}", f"F{row}", f"I{row}", "B59", "B60"):
            ws[self._resolve_writable_cell(ws, cell_ref)].alignment = Alignment(wrap_text=True, vertical="center")

        wb.save(excel_path)
        if self.logger:
            self.logger.info(f"批次 Excel 已写入第 {index} 个商品：{excel_path}")

    def write_product_excel(self, excel_path: Path, product_data: dict, product_files: dict) -> None:
        wb = load_workbook(excel_path)
        ws = wb.active

        values = {
            "商品标题": product_data.get("title", ""),
            "商品链接": product_data.get("url", ""),
            "商品ID": product_data.get("product_id", ""),
            "店铺名称": product_data.get("shop_name", ""),
            "商品价格": product_data.get("price", ""),
            "销量": product_data.get("sales", ""),
            "主图素材路径": product_files.get("main_image_folder", ""),
            "副图素材路径": product_files.get("sub_image_folder", ""),
            "详情页素材路径": product_files.get("detail_image_folder", ""),
            "详情页长图路径": product_files.get("detail_long_image_path", ""),
            "采集时间": product_data.get("collect_time", datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
            "失败原因": product_data.get("error_reason", ""),
        }

        for field, value in values.items():
            cell = self.mapping.get(field)
            if cell:
                self._set_cell_value(ws, cell, value, field)

        self._write_sku(ws, product_data.get("sku_list", []))
        wb.save(excel_path)
        if self.logger:
            self.logger.info(f"Excel 写入完成：{excel_path}")

    def _write_sku(self, ws, sku_list: list[dict[str, Any]]) -> None:
        start_row = int(self.mapping.get("SKU起始行", 20))
        col_map = self.mapping.get("SKU列映射", {})
        for offset, sku in enumerate(sku_list):
            row = start_row + offset
            values = {
                "SKU名称": sku.get("name", ""),
                "规格": sku.get("spec", ""),
                "价格": sku.get("price", ""),
                "库存": sku.get("stock", ""),
            }
            for field, col in col_map.items():
                if col:
                    self._set_cell_value(ws, f"{col}{row}", values.get(field, ""), f"SKU-{field}")

    def _set_cell_value(self, ws, cell_ref: str, value: Any, field_name: str = "") -> str:
        writable_cell = self._resolve_writable_cell(ws, cell_ref)
        if writable_cell != cell_ref and self.logger:
            self.logger.info(f"Excel 映射 {field_name}={cell_ref} 位于合并区域，已写入左上角 {writable_cell}。")
        try:
            ws[writable_cell] = value
        except AttributeError as exc:
            if "MergedCell" not in str(exc):
                raise
            fallback_cell = self._find_merged_parent_cell(ws, writable_cell)
            if fallback_cell == writable_cell:
                raise
            if self.logger:
                self.logger.info(
                    f"Excel 映射 {field_name}={cell_ref} 写入时命中只读合并格，已兜底写入 {fallback_cell}。"
                )
            ws[fallback_cell] = value
            return fallback_cell
        return writable_cell

    def _format_sku_prices(self, sku_list: list[dict[str, Any]]) -> str:
        lines: list[str] = []
        for idx, sku in enumerate(sku_list, start=1):
            spec = sku.get("spec") or sku.get("name") or f"SKU{idx}"
            price = sku.get("price", "")
            parts = [str(spec)]
            if price != "":
                parts.append(f"价格:{price}")
            lines.append("  ".join(parts))
        return "\n".join(lines)

    def _insert_main_image(self, ws, cell_ref: str, image_path: str) -> None:
        if not image_path:
            return
        path = Path(image_path)
        if not path.exists():
            return
        anchor = self._resolve_writable_cell(ws, cell_ref)
        try:
            image = XLImage(str(path))
        except Exception as exc:
            if self.logger:
                self.logger.error(f"主图插入 Excel 失败：{path}，原因：{exc}")
            return
        image.width = self._cm_to_pixels(11.55)
        image.height = self._cm_to_pixels(9.87)
        ws.add_image(image, anchor)

    def _cm_to_pixels(self, value: float) -> int:
        return round(value * 96 / 2.54)

    def _resolve_writable_cell(self, ws, cell_ref: str) -> str:
        row, col = coordinate_to_tuple(cell_ref)
        for merged_range in ws.merged_cells.ranges:
            if merged_range.min_row <= row <= merged_range.max_row and merged_range.min_col <= col <= merged_range.max_col:
                return ws.cell(merged_range.min_row, merged_range.min_col).coordinate
        return cell_ref

    def _find_merged_parent_cell(self, ws, cell_ref: str) -> str:
        cell = ws[cell_ref]
        if not isinstance(cell, MergedCell):
            return cell_ref
        for merged_range in ws.merged_cells.ranges:
            if cell.coordinate in merged_range:
                return ws.cell(merged_range.min_row, merged_range.min_col).coordinate
        return cell_ref


def write_batch_summary(batch_dir: Path, tasks: list[dict[str, Any]]) -> str:
    wb = Workbook()
    ws = wb.active
    ws.title = "任务汇总"
    headers = [
        "序号",
        "商品标题",
        "商品链接",
        "商品ID",
        "店铺名",
        "价格",
        "主图数量",
        "副图数量",
        "详情图数量",
        "状态",
        "失败原因",
        "商品文件夹路径",
        "Excel 路径",
        "采集时间",
    ]
    ws.append(headers)
    for idx, task in enumerate(tasks, start=1):
        data = task.get("product_data", {})
        files = task.get("product_files", {})
        ws.append(
            [
                idx,
                data.get("title", ""),
                data.get("url", task.get("url", "")),
                data.get("product_id", ""),
                data.get("shop_name", ""),
                data.get("price", ""),
                1 if files.get("main_image_path") else 0,
                len(files.get("sub_image_paths", [])),
                len(files.get("detail_image_paths", [])),
                task.get("status", ""),
                data.get("error_reason", task.get("error_reason", "")),
                files.get("product_folder", ""),
                files.get("excel_path", ""),
                data.get("collect_time", ""),
            ]
        )
    for col in ws.columns:
        max_len = max(len(str(cell.value or "")) for cell in col)
        ws.column_dimensions[col[0].column_letter].width = min(max(max_len + 2, 12), 50)
    path = batch_dir / "任务汇总.xlsx"
    wb.save(path)
    return str(path)
