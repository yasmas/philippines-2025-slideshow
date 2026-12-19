#!/usr/bin/env python3
"""Export only the files the slideshow references, for GitHub Pages.

    python3 Web/tools/export_pages.py DEST      # copy the site into an empty DEST
    python3 Web/tools/export_pages.py --check   # size check only
Fails if the published site would exceed 1 GiB.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
from pathlib import Path

WEB = Path(__file__).resolve().parents[1]
STATIC = {"index.html", "style.css", "app.js", "playback_plan.js", "manifest.js", "fonts.css",
          "site.webmanifest", "assets/icon-180.png", "assets/icon-192.png", "assets/icon-512.png"}
LIMIT = 2**30


def referenced_files() -> set[str]:
    manifest = json.loads((WEB / "manifest.json").read_text(encoding="utf-8"))
    files = set(STATIC)
    for slide in manifest["slides"]:
        for item in slide.get("items", [slide]):
            files.update(item[key] for key in ("src", "thumb", "poster") if item.get(key))
    files.update(track["file"] for track in manifest.get("music", []))
    files.update(re.findall(r"url\((assets/fonts/[^)]+)\)", (WEB / "fonts.css").read_text()))
    for name in files:
        source = WEB / name
        if source.is_symlink() or not source.is_file() or not source.resolve().is_relative_to(WEB):
            raise FileNotFoundError(f"Missing or unsafe site file: {name}")
    return files


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, nargs="?")
    parser.add_argument("--check", action="store_true", help="verify without copying")
    args = parser.parse_args()
    files = referenced_files()
    size = sum((WEB / name).stat().st_size for name in files)
    print(f"{len(files)} files, {size / 2**20:.1f} MiB of {LIMIT / 2**20:.0f} MiB")
    unreferenced = [p for p in (WEB / "assets").rglob("*") if p.is_file() and str(p.relative_to(WEB)) not in files]
    if unreferenced:
        print(f"note: {len(unreferenced)} unreferenced asset(s) are not published, e.g. {unreferenced[0].name}")
    if size > LIMIT:
        raise SystemExit("Site exceeds the 1 GiB budget: lower the longest clips' bitrate first")
    if args.check:
        return
    if args.destination is None:
        raise SystemExit("Give a destination directory, or --check")
    destination = args.destination.resolve()
    if destination.exists() and any(destination.iterdir()):
        raise SystemExit(f"Destination must be empty: {destination}")
    for name in sorted(files):
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(WEB / name, target)
    (destination / ".nojekyll").touch()
    print(f"Exported to {destination}")


if __name__ == "__main__":
    main()
