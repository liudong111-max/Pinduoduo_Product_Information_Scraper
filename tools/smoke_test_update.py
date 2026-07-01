from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pdd_competitor_collector.core.updater import build_manifest, diff_manifests, save_manifest


def main() -> int:
    test_root = ROOT / "tmp_smoke_update"
    old_dir = test_root / "old"
    new_dir = test_root / "new"
    if test_root.exists():
        shutil.rmtree(test_root)

    (old_dir / "app").mkdir(parents=True)
    (new_dir / "app").mkdir(parents=True)
    (old_dir / "app" / "keep.txt").write_text("same", encoding="utf-8")
    (old_dir / "app" / "change.txt").write_text("old", encoding="utf-8")
    (old_dir / "app" / "delete.txt").write_text("delete", encoding="utf-8")

    (new_dir / "app" / "keep.txt").write_text("same", encoding="utf-8")
    (new_dir / "app" / "change.txt").write_text("new", encoding="utf-8")
    (new_dir / "app" / "add.txt").write_text("add", encoding="utf-8")

    old_manifest = build_manifest(old_dir, "0.2.0")
    new_manifest = build_manifest(new_dir, "0.2.1")
    save_manifest(old_manifest, test_root / "old_manifest.json")
    save_manifest(new_manifest, test_root / "new_manifest.json")

    plan = diff_manifests(old_manifest, new_manifest)
    download_paths = sorted(item.path for item in plan.files_to_download)
    assert plan.current_version == "0.2.0"
    assert plan.target_version == "0.2.1"
    assert download_paths == ["app/add.txt", "app/change.txt"]
    assert plan.files_to_delete == ["app/delete.txt"]
    assert plan.has_changes
    assert plan.total_download_size == len("add".encode("utf-8")) + len("new".encode("utf-8"))

    shutil.rmtree(test_root)
    print("UPDATE_SMOKE_TEST_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
