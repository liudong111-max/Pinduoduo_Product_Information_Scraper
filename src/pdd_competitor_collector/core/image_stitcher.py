from __future__ import annotations

from pathlib import Path

from PIL import Image


class ImageStitcher:
    def __init__(self, quality: int = 90, logger=None):
        self.quality = quality
        self.logger = logger

    def stitch_detail_images(self, detail_folder: Path, filename_prefix: str = "") -> str:
        filename_prefix = filename_prefix.strip()
        image_paths = sorted(
            [
                p
                for p in detail_folder.iterdir()
                if p.is_file()
                and p.name.endswith("_详情图.jpg")
                and (not filename_prefix or p.name.startswith(f"{filename_prefix}_"))
            ]
        )
        if not image_paths:
            if self.logger:
                self.logger.info("没有详情图，跳过详情页长图生成。")
            return ""

        images: list[Image.Image] = []
        try:
            for path in image_paths:
                img = Image.open(path).convert("RGB")
                images.append(img)

            target_width = images[0].width
            normalized: list[Image.Image] = []
            for img in images:
                if img.width != target_width:
                    new_height = int(img.height * (target_width / img.width))
                    img = img.resize((target_width, new_height))
                normalized.append(img)

            total_height = sum(img.height for img in normalized)
            stitched = Image.new("RGB", (target_width, total_height), "white")
            y = 0
            for img in normalized:
                stitched.paste(img, (0, y))
                y += img.height

            long_image_name = f"{filename_prefix}_详情页长图.jpg" if filename_prefix else "详情页长图.jpg"
            output_path = detail_folder / long_image_name
            stitched.save(output_path, "JPEG", quality=self.quality)
            if self.logger:
                self.logger.info(f"详情页长图生成成功：{output_path}")
            return str(output_path)
        except Exception as exc:
            if self.logger:
                self.logger.error(f"详情页长图生成失败：{exc}")
            return ""
        finally:
            for img in images:
                try:
                    img.close()
                except Exception:
                    pass
