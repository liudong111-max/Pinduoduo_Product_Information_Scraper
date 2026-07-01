from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any


class TaskStorage:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    batch_dir TEXT,
                    url TEXT,
                    status TEXT,
                    title TEXT,
                    shop_name TEXT,
                    price TEXT,
                    error_reason TEXT,
                    product_folder TEXT,
                    excel_path TEXT,
                    payload_json TEXT,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

    def upsert_task(self, batch_dir: str, url: str, payload: dict[str, Any]) -> None:
        payload_json = json.dumps(payload, ensure_ascii=False)
        with self._connect() as conn:
            row = conn.execute(
                "SELECT id FROM tasks WHERE batch_dir=? AND url=?",
                (batch_dir, url),
            ).fetchone()
            values = (
                payload.get("status", ""),
                payload.get("title", ""),
                payload.get("shop_name", ""),
                str(payload.get("price", "")),
                payload.get("error_reason", ""),
                payload.get("product_folder", ""),
                payload.get("excel_path", ""),
                payload_json,
                batch_dir,
                url,
            )
            if row:
                conn.execute(
                    """
                    UPDATE tasks
                    SET status=?, title=?, shop_name=?, price=?, error_reason=?,
                        product_folder=?, excel_path=?, payload_json=?,
                        updated_at=CURRENT_TIMESTAMP
                    WHERE batch_dir=? AND url=?
                    """,
                    values,
                )
            else:
                conn.execute(
                    """
                    INSERT INTO tasks (
                        status, title, shop_name, price, error_reason,
                        product_folder, excel_path, payload_json, batch_dir, url
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    values,
                )
