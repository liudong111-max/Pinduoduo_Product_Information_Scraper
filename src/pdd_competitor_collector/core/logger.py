from __future__ import annotations

import logging
from pathlib import Path
from typing import Callable


class AppLogger:
    def __init__(self, log_path: Path, ui_callback: Callable[[str], None] | None = None):
        self.ui_callback = ui_callback
        log_path.parent.mkdir(parents=True, exist_ok=True)
        self.logger = logging.getLogger("pdd_competitor_tool")
        self.logger.setLevel(logging.INFO)
        self.logger.handlers.clear()

        formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
        file_handler = logging.FileHandler(log_path, encoding="utf-8")
        file_handler.setFormatter(formatter)
        self.logger.addHandler(file_handler)

    def info(self, message: str) -> None:
        self.logger.info(message)
        if self.ui_callback:
            self.ui_callback(message)

    def error(self, message: str) -> None:
        self.logger.error(message)
        if self.ui_callback:
            self.ui_callback(f"错误：{message}")
