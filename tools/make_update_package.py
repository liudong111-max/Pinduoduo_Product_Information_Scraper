from __future__ import annotations

import argparse
import json
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pdd_competitor_collector.core.updater import diff_manifests, load_manifest, save_manifest


def copy_delta_files(release_dir: Path, package_dir: Path, paths: list[str]) -> None:
    files_dir = package_dir / "files"
    for relative in paths:
        source = release_dir / relative
        target = files_dir / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)


def zip_dir(source_dir: Path, output_zip: Path) -> None:
    output_zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output_zip, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(item for item in source_dir.rglob("*") if item.is_file()):
            archive.write(path, path.relative_to(source_dir).as_posix())


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a delta update package from two manifests.")
    parser.add_argument("--old-manifest", required=True, type=Path)
    parser.add_argument("--new-manifest", required=True, type=Path)
    parser.add_argument("--release-dir", required=True, type=Path, help="Directory containing the new release files.")
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()

    old_manifest = load_manifest(args.old_manifest)
    new_manifest = load_manifest(args.new_manifest)
    plan = diff_manifests(old_manifest, new_manifest)

    package_name = f"update_{plan.current_version}_to_{plan.target_version}"
    package_dir = args.output_dir / package_name
    if package_dir.exists():
        shutil.rmtree(package_dir)
    package_dir.mkdir(parents=True)

    download_paths = [item.path for item in plan.files_to_download]
    copy_delta_files(args.release_dir, package_dir, download_paths)

    save_manifest(new_manifest, package_dir / "update_manifest.json")
    (package_dir / "update_plan.json").write_text(
        json.dumps(
            {
                "from_version": plan.current_version,
                "to_version": plan.target_version,
                "files_to_download": download_paths,
                "files_to_delete": plan.files_to_delete,
                "total_download_size": plan.total_download_size,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    output_zip = args.output_dir / f"{package_name}.zip"
    if output_zip.exists():
        output_zip.unlink()
    zip_dir(package_dir, output_zip)

    print(f"Update package written: {output_zip}")
    print(f"Changed files: {len(download_paths)}")
    print(f"Deleted files: {len(plan.files_to_delete)}")
    print(f"Download size: {plan.total_download_size} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
