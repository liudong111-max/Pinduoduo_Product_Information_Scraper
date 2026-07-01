from __future__ import annotations

from typing import Any
from urllib.parse import urljoin

from playwright.sync_api import Page


RANK_PAGE_MARKERS = ("sjs_cat_rank_list.html", "rank_list")


def is_rank_list_url(url: str) -> bool:
    return any(marker in (url or "") for marker in RANK_PAGE_MARKERS)


def extract_rank_items(page: Page, count: int) -> list[dict[str, Any]]:
    page.wait_for_function(
        """() => {
            const raw = window.rawData || {};
            const tabDataMap = raw.store?.tabDataMap || {};
            return Object.values(tabDataMap).some(item => Array.isArray(item?.goods_list) && item.goods_list.length);
        }""",
        timeout=30000,
    )
    rows = page.evaluate(
        """(count) => {
            const raw = window.rawData || {};
            const store = raw.store || {};
            const tabDataMap = store.tabDataMap || {};
            const tabs = Object.values(tabDataMap);
            const tab = tabs.find(item => Array.isArray(item?.goods_list) && item.goods_list.length) || {};
            return {
                title: document.title,
                listName: tab.tab_name || '',
                goods: (tab.goods_list || []).slice(0, count).map((goods, index) => ({
                    rank: index + 1,
                    goods_id: goods.goods_id || '',
                    goods_name: goods.goods_name || goods.short_name || '',
                    link_url: goods.link_url || '',
                    daily_sales_text: goods.ext?.group_order_info?.text || '',
                    sales_tip: goods.sales_tip || '',
                    sales_text: goods.sales_text || '',
                    rank_text: goods.ext?.tag_text || '',
                    price_cent: goods.min_on_sale_group_price || goods.price || ''
                }))
            };
        }""",
        max(1, count),
    )
    items: list[dict[str, Any]] = []
    for goods in rows.get("goods", []):
        goods_id = goods.get("goods_id", "")
        link_url = goods.get("link_url") or f"goods.html?goods_id={goods_id}"
        items.append(
            {
                "url": urljoin("https://mobile.yangkeduo.com/", link_url),
                "source": "rank_list",
                "rank": goods.get("rank", ""),
                "rank_list_title": rows.get("title", ""),
                "rank_list_name": rows.get("listName", ""),
                "daily_sales_text": goods.get("daily_sales_text", ""),
                "rank_goods_name": goods.get("goods_name", ""),
                "rank_sales_tip": goods.get("sales_tip", ""),
                "rank_sales_text": goods.get("sales_text", ""),
                "rank_text": goods.get("rank_text", ""),
            }
        )
    return items
