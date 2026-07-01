from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


MANIFEST_NAME = "update_manifest.json"


@dataclass(frozen=True)
class ManifestFile:
    path: str
    size: int
    sha256: str
    url: str | None = None


@dataclass(frozen=True)
class UpdatePlan:
    current_version: str
    target_version: str
    files_to_download: list[ManifestFile]
    files_to_delete: list[str]

    @property
    def total_download_size(self) -> int:
        return sum(item.size for item in self.files_to_download)

    @property
    def has_changes(self) -> bool:
        return bool(self.files_to_download or self.files_to_delete)


def parse_version(version: str) -> tuple[int, ...]:
    parts: list[int] = []
    for part in version.split("."):
        number = "".join(ch for ch in part if ch.isdigit())
        parts.append(int(number or "0"))
    return tuple(parts)


def is_newer_version(target: str, current: str) -> bool:
    return parse_version(target) > parse_version(current)


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_manifest(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def save_manifest(manifest: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")


def build_manifest(app_dir: Path, version: str, base_url: str = "") -> dict[str, Any]:
    app_dir = app_dir.resolve()
    files: list[dict[str, Any]] = []
    for path in sorted(item for item in app_dir.rglob("*") if item.is_file()):
        relative = path.relative_to(app_dir).as_posix()
        file_info: dict[str, Any] = {
            "path": relative,
            "size": path.stat().st_size,
            "sha256": file_sha256(path),
        }
        if base_url:
            file_info["url"] = f"{base_url.rstrip('/')}/{relative}"
        files.append(file_info)

    return {
        "schema": 1,
        "version": version,
        "files": files,
    }


def _files_by_path(manifest: dict[str, Any]) -> dict[str, ManifestFile]:
    result: dict[str, ManifestFile] = {}
    for item in manifest.get("files", []):
        result[item["path"]] = ManifestFile(
            path=item["path"],
            size=int(item["size"]),
            sha256=item["sha256"],
            url=item.get("url"),
        )
    return result


def diff_manifests(current_manifest: dict[str, Any], target_manifest: dict[str, Any]) -> UpdatePlan:
    current_files = _files_by_path(current_manifest)
    target_files = _files_by_path(target_manifest)

    downloads: list[ManifestFile] = []
    for path, target_file in target_files.items():
        current_file = current_files.get(path)
        if current_file is None or current_file.sha256 != target_file.sha256:
            downloads.append(target_file)

    deletes = sorted(path for path in current_files if path not in target_files)

    return UpdatePlan(
        current_version=str(current_manifest.get("version", "0.0.0")),
        target_version=str(target_manifest.get("version", "0.0.0")),
        files_to_download=downloads,
        files_to_delete=deletes,
    )
