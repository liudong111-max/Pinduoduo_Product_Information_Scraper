from __future__ import annotations

import json
import os
import shutil
from pathlib import Path
from typing import Any


APP_DIR_NAME = "PddCompetitorCollector"


class ConfigManager:
    def __init__(self, package_root: Path):
        self.package_root = package_root
        self.resource_dir = package_root / "resources"
        self.default_config_path = self.resource_dir / "config" / "config.json"
        self.default_mapping_path = self.resource_dir / "config" / "excel_mapping.json"
        self.template_dir = self.resource_dir / "templates"

        self.user_dir = self._default_user_dir()
        self.config_dir = self.user_dir / "config"
        self.config_path = self.config_dir / "config.json"
        self.mapping_path = self.config_dir / "excel_mapping.json"
        self._ensure_user_files()

    def load_config(self) -> dict[str, Any]:
        config = self._load_json(self.config_path, {})
        return self._normalize_config(config)

    def save_config(self, config: dict[str, Any]) -> None:
        self._save_json(self.config_path, self._normalize_config(config))

    def load_mapping(self) -> dict[str, Any]:
        return self._load_json(self.mapping_path, {})

    def _ensure_user_files(self) -> None:
        self.config_dir.mkdir(parents=True, exist_ok=True)
        if not self.config_path.exists():
            config = self._load_json(self.default_config_path, {})
            self._save_json(self.config_path, self._normalize_config(config))
        if not self.mapping_path.exists() and self.default_mapping_path.exists():
            shutil.copy2(self.default_mapping_path, self.mapping_path)

    def _normalize_config(self, config: dict[str, Any]) -> dict[str, Any]:
        normalized = dict(config)
        template = str(normalized.get("excel_template_path", "")).strip()
        if not template or template.startswith("./templates") or template.startswith(".\\templates"):
            normalized["excel_template_path"] = str(self._default_template_path())
        output_dir = str(normalized.get("output_dir", "")).strip()
        if not output_dir or "绔炲搧" in output_dir:
            normalized["output_dir"] = str(self._default_output_dir())
        browser_profile = str(normalized.get("browser_user_data_dir", "")).strip()
        if not browser_profile or browser_profile.startswith("./"):
            normalized["browser_user_data_dir"] = str(self.user_dir / "browser_profile")
        chrome_user_data = str(normalized.get("chrome_user_data_dir", "")).strip()
        if not chrome_user_data or "Administrator" in chrome_user_data:
            normalized["chrome_user_data_dir"] = str(self._default_chrome_user_data_dir())
        normalized.setdefault("max_concurrent_tasks", 4)
        normalized.setdefault("rank_top_count", 4)
        return normalized

    def _default_template_path(self) -> Path:
        preferred = self.template_dir / "竞品分析模板.xlsx"
        if preferred.exists():
            return preferred
        matches = list(self.template_dir.glob("*.xlsx"))
        return matches[0] if matches else preferred

    def _default_output_dir(self) -> Path:
        desktop = Path.home() / "Desktop"
        base = desktop if desktop.exists() else Path.home() / "Documents"
        return base / "竞品分析"

    def _default_chrome_user_data_dir(self) -> Path:
        local_app_data = os.environ.get("LOCALAPPDATA")
        if local_app_data:
            return Path(local_app_data) / "Google" / "Chrome" / "User Data"
        return Path.home() / "AppData" / "Local" / "Google" / "Chrome" / "User Data"

    def _default_user_dir(self) -> Path:
        explicit = os.environ.get("PDD_COLLECTOR_USER_DIR")
        if explicit:
            return Path(explicit)
        app_data = os.environ.get("APPDATA")
        if app_data:
            return Path(app_data) / APP_DIR_NAME
        return Path.home() / f".{APP_DIR_NAME}"

    def _load_json(self, path: Path, default: dict[str, Any]) -> dict[str, Any]:
        if not path.exists():
            return default.copy()
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)

    def _save_json(self, path: Path, data: dict[str, Any]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
