from __future__ import annotations

from PySide6.QtWidgets import QTableWidget, QTableWidgetItem


TASK_COLUMNS = [
    "序号",
    "商品链接",
    "商品标题",
    "店铺名",
    "价格",
    "主图数量",
    "副图数量",
    "详情图数量",
    "状态",
    "失败原因",
    "本地文件夹路径",
    "Excel 路径",
]


class TaskTable(QTableWidget):
    def __init__(self):
        super().__init__(0, len(TASK_COLUMNS))
        self.setHorizontalHeaderLabels(TASK_COLUMNS)
        self.horizontalHeader().setStretchLastSection(True)

    def reset_tasks(self, links: list[str] | list[dict]) -> None:
        self.setRowCount(len(links))
        for row, item in enumerate(links):
            url = item.get("url", "") if isinstance(item, dict) else item
            values = [row + 1, url, "", "", "", "", "", "", "待采集", "", "", ""]
            for col, value in enumerate(values):
                self.setItem(row, col, QTableWidgetItem(str(value)))

    def update_task(self, row: int, task: dict) -> None:
        data = task.get("product_data", {})
        files = task.get("product_files", {})
        values = [
            task.get("index", row + 1),
            task.get("url", ""),
            data.get("title", ""),
            data.get("shop_name", ""),
            data.get("price", ""),
            1 if files.get("main_image_path") else "",
            len(files.get("sub_image_paths", [])) if files else "",
            len(files.get("detail_image_paths", [])) if files else "",
            task.get("status", ""),
            task.get("error_reason", data.get("error_reason", "")),
            files.get("product_folder", ""),
            files.get("excel_path", ""),
        ]
        if row >= self.rowCount():
            self.insertRow(row)
        for col, value in enumerate(values):
            self.setItem(row, col, QTableWidgetItem(str(value)))
