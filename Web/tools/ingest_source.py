#!/usr/bin/env python3
"""Copy the exported originals into local, high-quality masters.

Run from the project folder (re-run after re-exporting; only changed files are redone):
    .venv/bin/python Web/tools/ingest_source.py
Source/ (gitignored) then holds:
  metadata.json      exiftool dump of every original (dates, ratings, GPS, ...)
  master_sizes.json  pixel size of every photo master
  photos/            full size, JPEG q95, converted to sRGB by ColorSync (sips):
                     the Lightroom AVIFs are 10-bit BT.2020, which Pillow would wash out
  video/             1080p H.264 SDR masters made by avconvert (tone-maps the iPhone's HLG)
  thumbs/            small JPEGs for contact sheets and review
The originals are only read, never modified.
"""
from __future__ import annotations

import json
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image

from timeline import file_stem

ORIGINALS = Path("/Volumes/Photos2/Finalized/Travel/2025-12 Philippines")
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "Source"
MASTER_EDGE = 3840
SRGB = "/System/Library/ColorSync/Profiles/sRGB Profile.icc"
TAGS = ["-Directory", "-FileName", "-DateTimeOriginal", "-OffsetTimeOriginal", "-CreateDate", "-Model", "-Rating",
        "-ImageWidth", "-ImageHeight", "-Duration", "-GPSLatitude", "-GPSLongitude",
        "-Subject", "-HierarchicalSubject", "-Keywords", "-Title", "-Description"]


def fresh(target: Path, source: Path) -> bool:
    return target.exists() and target.stat().st_mtime >= source.stat().st_mtime


def photo(path: Path) -> str:
    target = OUT / "photos" / (file_stem(path.name) + ".jpg")
    thumb = OUT / "thumbs" / (file_stem(path.name) + ".jpg")
    if fresh(target, path) and fresh(thumb, path):
        return f"skip {path.name}"
    tmp = target.with_suffix(".tmp.jpg")
    # Full size: the web copy is resized exactly once, later, by prepare_media.py
    # (a second resize stacks halos on edges that are already sharpened).
    subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "95",
                    "--matchTo", SRGB, str(path), "--out", str(tmp)], check=True, capture_output=True)
    tmp.rename(target)
    with Image.open(target) as image:
        icc = image.info.get("icc_profile")
        image = image.convert("RGB")
        image.thumbnail((480, 480), Image.Resampling.LANCZOS)
        image.save(thumb, "JPEG", quality=80, icc_profile=icc)
    return f"photo {path.name}"


PHOTO_STEMS: set[str] = set()


def video_stem(path: Path, photo_stems: set[str]) -> str:
    """A clip that shares a photo's name (a Live Photo's movie) gets a _v suffix."""
    stem = file_stem(path.name)
    return stem + "_v" if stem in photo_stems else stem


def video(job: tuple[Path, str]) -> str:
    path, stem = job
    target = OUT / "video" / (stem + ".mp4")
    if not fresh(target, path):
        temporary = target.with_suffix(".tmp.mp4")
        subprocess.run(["avconvert", "-s", str(path), "-p", "Preset1920x1080", "-o", str(temporary), "--replace"],
                       check=True, capture_output=True)
        temporary.rename(target)
    thumb = OUT / "thumbs" / (stem + ".jpg")
    if not fresh(thumb, target):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "1", "-i", str(target), "-frames:v", "1",
                        "-vf", "scale=480:480:force_original_aspect_ratio=decrease", str(thumb)], check=True)
    return f"video {path.name}"


def main() -> None:
    if not ORIGINALS.is_dir():
        sys.exit(f"Originals folder is missing: {ORIGINALS}")
    for name in ("photos", "video", "thumbs"):
        (OUT / name).mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in ORIGINALS.rglob("*") if p.is_file() and not p.name.startswith("."))
    photos = [p for p in files if p.suffix.lower() in {".avif", ".jpg", ".jpeg", ".heic"}]
    videos = [p for p in files if p.suffix.lower() in {".mp4", ".mov"}]
    for group in (photos, videos):
        stems = [file_stem(p.name) for p in group]
        dupes = {s for s in stems if stems.count(s) > 1}
        if dupes:
            sys.exit(f"Duplicate file names across folders: {sorted(dupes)}")
    global PHOTO_STEMS
    PHOTO_STEMS = {file_stem(p.name) for p in photos}
    dump = subprocess.run(["exiftool", "-j", "-n", "-r", "-ext", "avif", "-ext", "jpg", "-ext", "heic",
                           "-ext", "mp4", "-ext", "mov", *TAGS, "."], cwd=ORIGINALS,
                          check=True, capture_output=True, text=True).stdout
    (OUT / "metadata.json").write_text(dump)
    with ProcessPoolExecutor(6) as pool:
        for i, result in enumerate(pool.map(photo, photos), 1):
            if i % 50 == 0 or i == len(photos):
                print(f"{i}/{len(photos)} photos ({result})", flush=True)
    sizes = {}
    for p in photos:
        with Image.open(OUT / "photos" / (file_stem(p.name) + ".jpg")) as im:
            sizes[file_stem(p.name)] = list(im.size)
    (OUT / "master_sizes.json").write_text(json.dumps(sizes, indent=0))
    with ProcessPoolExecutor(3) as pool:
        for i, result in enumerate(pool.map(video, [(v, video_stem(v, PHOTO_STEMS)) for v in videos]), 1):
            print(f"{i}/{len(videos)} {result}", flush=True)
    print("INGEST DONE", flush=True)


if __name__ == "__main__":
    main()
