from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pdd_competitor_collector.core.updater import MANIFEST_NAME, build_manifest, save_manifest
from pdd_competitor_collector.version import APP_VERSION


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate an update manifest for a release directory.")
    parser.add_argument("release_dir", type=Path, help="Directory produced by PyInstaller.")
    parser.add_argument("--version", default=APP_VERSION, help="Release version.")
    parser.add_argument("--base-url", default="", help="Base URL used by the updater to download files.")
    parser.add_argument("--output", type=Path, default=None, help="Output manifest path.")
    args = parser.parse_args()

    release_dir = args.release_dir.resolve()
    if not release_dir.exists():
        raise SystemExit(f"Release directory does not exist: {release_dir}")

    output = args.output or release_dir / MANIFEST_NAME
    manifest = build_manifest(release_dir, version=args.version, base_url=args.base_url)
    save_manifest(manifest, output)
    print(f"Manifest written: {output}")
    print(f"Version: {manifest['version']}")
    print(f"Files: {len(manifest['files'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
