from __future__ import annotations

import time
from pathlib import Path
from urllib.parse import urlparse

import requests


class ImageDownloader:
    def __init__(self, max_retry: int = 2, logger=None):
        self.max_retry = max_retry
        self.logger = logger

    def download_product_images(self, product_data: dict, product_files: dict) -> dict:
        main_urls = [product_data.get("main_image_url")] if product_data.get("main_image_url") else []
        sub_urls = product_data.get("sub_image_urls", [])
        detail_urls = product_data.get("detail_image_urls", [])
        prefix = product_files.get("file_prefix", "").strip()
        prefix = f"{prefix}_" if prefix else ""

        product_files["main_image_path"] = self._download_first(
            main_urls,
            Path(product_files["main_image_folder"]),
            f"{prefix}主图.jpg",
        )
        product_files["sub_image_paths"] = self._download_many(
            sub_urls,
            Path(product_files["sub_image_folder"]),
            "副图",
            prefix,
        )
        product_files["detail_image_paths"] = self._download_many(
            detail_urls,
            Path(product_files["detail_image_folder"]),
            "详情图",
            prefix,
        )
        return product_files

    def _download_first(self, urls: list[str], folder: Path, filename: str) -> str:
        if not urls:
            return ""
        path = folder / filename
        return str(path) if self._download(urls[0], path) else ""

    def _download_many(self, urls: list[str], folder: Path, label: str, prefix: str = "") -> list[str]:
        paths: list[str] = []
        for idx, url in enumerate(urls, start=1):
            path = folder / f"{prefix}{idx:03d}_{label}.jpg"
            if self._download(url, path):
                paths.append(str(path))
        return paths

    def _download(self, url: str, path: Path) -> bool:
        if not url:
            return False
        headers = {
            "User-Agent": "Mozilla/5.0",
            "Referer": "https://mobile.yangkeduo.com/",
        }
        last_error = ""
        for attempt in range(self.max_retry + 1):
            try:
                response = requests.get(url, headers=headers, timeout=30)
                response.raise_for_status()
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(response.content)
                if self.logger:
                    self.logger.info(f"图片下载成功：{path}")
                return True
            except Exception as exc:
                last_error = str(exc)
                time.sleep(1)
        if self.logger:
            self.logger.error(f"图片下载失败：{url}，原因：{last_error}")
        return False
