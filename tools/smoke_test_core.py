from __future__ import annotations

import json
import re
import shutil
import sys
import zipfile
from pathlib import Path

from openpyxl import Workbook, load_workbook
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from pdd_competitor_collector.core.excel_writer import ExcelWriter
from pdd_competitor_collector.core.extractor import _sku_spec_text
from pdd_competitor_collector.core.folder_manager import FolderManager
from pdd_competitor_collector.core.image_stitcher import ImageStitcher
from pdd_competitor_collector.core.task_manager import TaskManager


def main() -> int:
    parser = object.__new__(TaskManager)
    parsed_links = TaskManager.parse_links(
        parser,
        "https://mobile.yangkeduo.com/goods.html?ps=aaa\n"
        "https://mobile.yangkeduo.com/goods1.html?ps=bbb\n"
        "https://example.com/x",
    )
    assert parsed_links == [
        "https://mobile.yangkeduo.com/goods.html?ps=aaa",
        "https://mobile.yangkeduo.com/goods1.html?ps=bbb",
    ]
    repeated_links = TaskManager.parse_links(
        parser,
        "https://mobile.yangkeduo.com/goods.html?ps=aaahttps://mobile.yangkeduo.com/goods.html?ps=aaa",
    )
    assert repeated_links == ["https://mobile.yangkeduo.com/goods.html?ps=aaa"]

    assert _sku_spec_text(
        [
            {"spec_key": "时间", "spec_value": "正宗肇庆【大粒】源产芡实"},
            {"spec_key": "款式", "spec_value": "共和国堂芡实250g*1罐"},
        ]
    ) == "正宗肇庆【大粒】源产芡实+共和国堂芡实250g*1罐"

    test_root = ROOT / "tmp_smoke_test"
    if test_root.exists():
        shutil.rmtree(test_root)
    test_root.mkdir(parents=True)

    template_path = test_root / "template.xlsx"
    wb = Workbook()
    ws = wb.active
    ws["A1"] = "Template"
    wb.save(template_path)

    mapping = json.loads(
        (ROOT / "src" / "pdd_competitor_collector" / "resources" / "config" / "excel_mapping.json").read_text(
            encoding="utf-8"
        )
    )
    folder_manager = FolderManager(test_root / "采集结果")
    batch_dir = folder_manager.create_batch_folder("测试竞品")
    batch_files = folder_manager.create_batch_asset_folders(batch_dir)
    writer = ExcelWriter(mapping)
    excel_path = writer.copy_template_for_batch(template_path, Path(batch_files["excel_folder"]), "测试竞品")

    product_files = folder_manager.create_product_folders(batch_dir, 1, "测试商品标题", "123456")
    second_product_files = folder_manager.create_product_folders(batch_dir, 2, "第二个商品", "654321")

    detail_dir = Path(product_files["detail_image_folder"])
    prefix = product_files["file_prefix"]
    Image.new("RGB", (100, 60), "red").save(detail_dir / f"{prefix}_001_详情图.jpg", quality=90)
    Image.new("RGB", (50, 40), "blue").save(detail_dir / f"{prefix}_002_详情图.jpg", quality=90)
    long_path = ImageStitcher(quality=90).stitch_detail_images(detail_dir, prefix)
    product_files["detail_long_image_path"] = long_path
    product_files["main_image_path"] = str(Path(product_files["main_image_folder"]) / f"{prefix}_主图.jpg")
    Image.new("RGB", (120, 120), "green").save(product_files["main_image_path"], quality=90)
    product_files["sub_image_paths"] = []
    product_files["detail_image_paths"] = [
        str(detail_dir / f"{prefix}_001_详情图.jpg"),
        str(detail_dir / f"{prefix}_002_详情图.jpg"),
    ]

    product_data = {
        "url": "https://mobile.yangkeduo.com/goods.html?ps=test",
        "product_id": "123456",
        "title": "测试商品标题",
        "shop_name": "测试店铺",
        "price": "9.9-19.9",
        "sales": "测试销量",
        "daily_sales_text": "24小时内100+人拼单",
        "sku_list": [{"name": "SKU1", "spec": "规格A", "price": "9.9", "stock": 10}],
        "collect_time": "2026-06-29 10:00:00",
        "error_reason": "",
    }

    product_files["excel_path"] = excel_path
    second_product_files["excel_path"] = excel_path
    writer.write_batch_product_row(Path(excel_path), product_data, product_files, 1)
    second_product_data = {**product_data, "title": "第二个商品标题", "shop_name": "第二个店铺"}
    writer.write_batch_product_row(Path(excel_path), second_product_data, second_product_files, 2)
    checked = load_workbook(excel_path).active
    assert checked["A1"].value == "Template"
    assert checked["A3"].value == "测试店铺"
    assert checked["B3"].value == product_data["url"]
    assert "规格A" in checked["E3"].value
    assert "价格:9.9" in checked["E3"].value
    assert "库存" not in checked["E3"].value
    assert checked["F3"].value == "24小时内100+人拼单"
    assert checked["I3"].value == "测试商品标题"
    assert checked["B59"].value == "测试商品标题"
    assert checked["B60"].value == "第二个商品标题"
    assert len(checked._images) == 1

    with zipfile.ZipFile(excel_path) as archive:
        drawing_name = next(
            name for name in archive.namelist() if name.startswith("xl/drawings/drawing") and name.endswith(".xml")
        )
        drawing_xml = archive.read(drawing_name).decode("utf-8")
    ext_match = re.search(r'<ext cx="(\d+)" cy="(\d+)"', drawing_xml)
    assert ext_match
    assert ext_match.group(1) == "4162425"
    assert ext_match.group(2) == "3552825"

    required_dirs = ["主图素材", "副图素材", "详情页素材", "主图", "副图", "详情图", "sku图", "产品三面图"]
    product_dir = Path(product_files["product_folder"])
    assert sorted(p.name for p in product_dir.iterdir() if p.is_dir()) == sorted(required_dirs)
    assert Path(product_files["main_image_path"]).parent.name == "主图素材"
    assert Path(product_files["detail_image_paths"][0]).parent.name == "详情页素材"
    assert Path(excel_path).parent == product_dir
    assert Path(excel_path).name == "测试竞品.xlsx"
    assert len(list(product_dir.glob("*.xlsx"))) == 1
    assert not (product_dir / "Excel表").exists()
    assert not (product_dir / "任务汇总.xlsx").exists()
    assert second_product_files["excel_path"] == product_files["excel_path"]
    print("CORE_SMOKE_TEST_OK")
    print(product_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
