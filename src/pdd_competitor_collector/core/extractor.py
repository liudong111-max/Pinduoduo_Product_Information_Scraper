from __future__ import annotations

from datetime import datetime
from typing import Any

from playwright.sync_api import Page


def _price(value: Any) -> str:
    if value is None or value == "":
        return ""
    try:
        number = float(value)
        if number >= 1000:
            number = number / 100
        return f"{number:g}"
    except Exception:
        return str(value)


def _image_url(item: Any) -> str:
    if isinstance(item, str):
        return item
    if isinstance(item, dict):
        return item.get("url") or item.get("imageUrl") or item.get("imgUrl") or ""
    return ""


def _sku_spec_text(specs: list[dict[str, Any]]) -> str:
    spec_values = [
        str(spec.get("spec_value") or spec.get("specValue") or spec.get("value") or "").strip()
        for spec in specs
    ]
    return "+".join(item for item in spec_values if item)


def extract_product_data(page: Page, url: str) -> dict[str, Any]:
    """
    从拼多多商品详情页提取数据。

    当前版本使用已经验证过的真实浏览器方案：
    1. Playwright 打开有界面 Chromium；
    2. 等页面 JavaScript 写入 window.rawData；
    3. 从 store.initDataObj.goods / mall / oakData.review 提取数据。

    如果后期你的页面结构变化，只需要替换本函数内部提取逻辑，
    但返回字段仍保持 product_data 统一结构。
    """
    page.wait_for_function(
        "() => Boolean(window.rawData && window.rawData.store && window.rawData.store.initDataObj)",
        timeout=30000,
    )
    raw = page.evaluate("() => window.rawData")
    init = raw.get("store", {}).get("initDataObj", {})
    goods = init.get("goods", {})
    mall = init.get("mall", {})
    review = init.get("oakData", {}).get("review", {})

    top_gallery = [_image_url(item) for item in goods.get("topGallery", [])]
    top_gallery = [item for item in top_gallery if item]
    detail_gallery = [_image_url(item) for item in goods.get("detailGallery", [])]
    detail_gallery = [item for item in detail_gallery if item]

    min_group = goods.get("minGroupPrice")
    max_group = goods.get("maxGroupPrice")
    price = _price(min_group)
    if max_group not in (None, "", min_group):
        price = f"{_price(min_group)}-{_price(max_group)}"

    sku_list = []
    for sku in goods.get("skus", []):
        specs = sku.get("specs", [])
        spec_text = _sku_spec_text(specs)
        sku_list.append(
            {
                "name": spec_text,
                "spec": spec_text,
                "price": _price(sku.get("groupPrice")),
                "stock": sku.get("quantity", ""),
                "sku_id": sku.get("skuID") or sku.get("skuId") or "",
            }
        )

    return {
        "url": page.url or url,
        "product_id": str(goods.get("goodsID") or goods.get("goodsId") or ""),
        "title": goods.get("goodsName") or goods.get("goods_name") or page.title(),
        "shop_name": mall.get("mallName") or mall.get("mall_name") or "",
        "price": price,
        "sales": mall.get("salesTip") or mall.get("mallSalesTip") or "",
        "sku_list": sku_list,
        "main_image_url": top_gallery[0] if top_gallery else "",
        "sub_image_urls": top_gallery[1:],
        "detail_image_urls": detail_gallery,
        "description_text": review.get("mallReviewEntranceInfo", {}).get("titleText", ""),
        "collect_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "status": "",
        "error_reason": "",
    }
