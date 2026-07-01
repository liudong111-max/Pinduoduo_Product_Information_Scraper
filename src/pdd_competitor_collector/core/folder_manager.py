from __future__ import annotations

import re
from pathlib import Path


INVALID_CHARS = r'<>:"/\|?*'


def sanitize_filename(value: str, max_length: int = 60) -> str:
    value = value or "未命名商品"
    value = "".join("_" if ch in INVALID_CHARS else ch for ch in value)
    value = re.sub(r"\s+", " ", value).strip(" .")
    if len(value) > max_length:
        value = value[:max_length].rstrip(" .")
    return value or "未命名商品"


class FolderManager:
    def __init__(self, output_dir: Path):
        self.output_dir = output_dir

    def create_batch_folder(self, competitor_name: str) -> Path:
        safe_name = sanitize_filename(competitor_name or "未命名竞品", 80)
        batch_dir = self._unique_folder(self.output_dir / safe_name)
        batch_dir.mkdir(parents=True, exist_ok=True)
        return batch_dir

    def _unique_folder(self, base: Path) -> Path:
        if not base.exists():
            return base
        for idx in range(2, 1000):
            candidate = base.with_name(f"{base.name}_{idx}")
            if not candidate.exists():
                return candidate
        raise FileExistsError(f"同名采集文件夹过多，请换一个竞品名字：{base}")

    def create_batch_asset_folders(self, batch_dir: Path) -> dict[str, str]:
        main_folder = batch_dir / "主图素材"
        sub_folder = batch_dir / "副图素材"
        detail_folder = batch_dir / "详情页素材"
        manual_main_folder = batch_dir / "主图"
        manual_sub_folder = batch_dir / "副图"
        manual_detail_folder = batch_dir / "详情图"
        sku_folder = batch_dir / "sku图"
        product_three_side_folder = batch_dir / "产品三面图"
        for folder in (
            main_folder,
            sub_folder,
            detail_folder,
            manual_main_folder,
            manual_sub_folder,
            manual_detail_folder,
            sku_folder,
            product_three_side_folder,
        ):
            folder.mkdir(parents=True, exist_ok=True)
        return {
            "product_folder": str(batch_dir),
            "main_image_folder": str(main_folder),
            "sub_image_folder": str(sub_folder),
            "detail_image_folder": str(detail_folder),
            "manual_main_image_folder": str(manual_main_folder),
            "manual_sub_image_folder": str(manual_sub_folder),
            "manual_detail_image_folder": str(manual_detail_folder),
            "sku_image_folder": str(sku_folder),
            "product_three_side_image_folder": str(product_three_side_folder),
            "excel_folder": str(batch_dir),
        }

    def create_product_folders(self, batch_dir: Path, index: int, title: str, product_id: str) -> dict[str, str]:
        safe_title = sanitize_filename(title, 45)
        safe_id = sanitize_filename(product_id or "unknown", 24)
        folders = self.create_batch_asset_folders(batch_dir)
        file_prefix = f"{index:03d}_{safe_title}_{safe_id}"
        return {
            **folders,
            "file_prefix": file_prefix,
            "main_image_path": "",
            "sub_image_paths": [],
            "detail_image_paths": [],
            "detail_long_image_path": "",
            "excel_path": "",
        }
