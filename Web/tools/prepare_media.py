#!/usr/bin/env python3
"""Make the web assets the manifest references, from the local masters in Source/.

Run from the project folder after build_manifest.py:
    .venv/bin/python Web/tools/prepare_media.py [--check]
Photos: JPEG q85 progressive, inside 3840x2160 (portrait 2160x3840), sRGB kept.
Videos: H.264 High + AAC, 1080p, faststart, CRF 20 capped at 8 Mbit/s.
A file is rebuilt when its master is newer or its encode settings changed.
Assets the manifest no longer references are deleted. --check only reports.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "Source"
WEB = ROOT / "Web"
ASSETS = WEB / "assets"
STAMPS = WEB / "tools/asset_stamps.json"  # settings each asset was built with
PHOTO_Q = 85
MAP_Q = 90
THUMB_EDGE, THUMB_Q = 480, 76
POSTER_Q = 82
# Per-clip video overrides, e.g. {"IMG_6347": {"maxrate": "6M"}} if over budget.
VIDEO_OVERRIDES: dict[str, dict] = {}
# Clips in the Quick show (3★) keep full quality; Full-only clips (2★) give up
# bitrate first so the site stays under 1 GiB.
VIDEO_FULL_ONLY_DEFAULT = {"crf": 22, "maxrate": "5M"}
VIDEO_DEFAULT = {"crf": 20, "maxrate": "8M"}


def fit(size: tuple[int, int]) -> tuple[int, int]:
    w, h = size
    box = (3840, 2160) if w >= h else (2160, 3840)
    scale = min(1, box[0] / w, box[1] / h)
    return round(w * scale), round(h * scale)


# One resize, from the full-size master straight to the web size. iPhone
# pictures come already sharpened by Apple, so they get the soft triangle filter
# (no overshoot); camera pictures (unsharpened in Lightroom) get bicubic, which
# keeps their detail with very little halo. Never Lanczos: its ringing etches
# bright outlines around already-sharp edges.
PHOTO_FILTER_VERSION = "single-pass-v1"


def photo_filter(stem: str) -> Image.Resampling:
    return Image.Resampling.BILINEAR if stem.startswith("IMG_") else Image.Resampling.BICUBIC


def make_photo(job: tuple[str, str, int]) -> str:
    stem, master, quality = job
    with Image.open(master) as im:
        icc = im.info.get("icc_profile")
        im = im.convert("RGB")
        resample = photo_filter(stem)
        full = im.resize(fit(im.size), resample, reducing_gap=3.0) if fit(im.size) != im.size else im
        full.save(ASSETS / "photos" / f"{stem}.jpg", "JPEG", quality=quality, optimize=True,
                  progressive=True, icc_profile=icc)
        thumb = full.copy(); thumb.thumbnail((THUMB_EDGE, THUMB_EDGE), resample, reducing_gap=3.0)
        thumb.save(ASSETS / "thumbs" / f"{stem}.jpg", "JPEG", quality=THUMB_Q, optimize=True,
                   progressive=True, icc_profile=icc)
    return stem


def make_video(job: tuple[str, float, float, dict]) -> str:
    stem, start, end, opts = job
    master = SOURCE / "video" / f"{stem}.mp4"
    duration = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                              "-of", "csv=p=0", str(master)]))
    out = ASSETS / "video" / f"{stem}.mp4"
    tmp = out.with_suffix(".tmp.mp4")
    cmd = ["ffmpeg", "-v", "error", "-y", "-ss", str(start), "-i", str(master), "-t", str(duration - start - end),
           "-c:v", "libx264", "-preset", "slow", "-profile:v", "high", "-crf", str(opts["crf"]),
           "-maxrate", opts["maxrate"], "-bufsize", "16M", "-pix_fmt", "yuv420p",
           "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
           *(["-af", f"volume={opts['audio_gain']},alimiter=limit=0.89:level=false"] if opts.get("audio_gain") else []),
           *(["-af", opts["audio_filter"], "-ar", "48000"] if opts.get("audio_filter") else []),
           "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(tmp)]
    subprocess.run(cmd, check=True)
    tmp.rename(out)
    # Poster = first frame of the edited clip, so the hand-off is seamless.
    poster = ASSETS / "posters" / f"{stem}.jpg"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(out), "-frames:v", "1", "-q:v", "3", str(poster)], check=True)
    with Image.open(poster) as im:
        im.thumbnail((THUMB_EDGE, THUMB_EDGE), Image.Resampling.LANCZOS)
        im.save(ASSETS / "thumbs" / f"{stem}.jpg", "JPEG", quality=THUMB_Q, optimize=True, progressive=True)
    return stem


def wanted() -> tuple[dict[str, tuple], dict[str, tuple]]:
    manifest = json.loads((WEB / "manifest.json").read_text())
    trims = manifest.get("videoTrim", {})
    photos, videos = {}, {}
    for slide in manifest["slides"]:
        for item in slide.get("items", [slide]):
            if item.get("kind", slide["kind"]) in ("photo", "pair", "map") and "src" in item:
                stem = item["id"]
                master = SOURCE / "photos" / (f"{stem}.png" if slide["kind"] == "map" else f"{stem}.jpg")
                photos[stem] = (str(master), MAP_Q if slide["kind"] == "map" else PHOTO_Q)
            elif slide["kind"] == "video":
                start, end = trims.get(item["id"], (0, 0))
                base = VIDEO_DEFAULT if slide.get("rating", 3) >= 3 and not slide.get("fullOnly") else VIDEO_FULL_ONLY_DEFAULT
                videos[item["id"]] = (start, end, {**base, **VIDEO_OVERRIDES.get(item["id"], {})})
    return photos, videos


def stamp(*parts) -> str:
    return hashlib.sha1(json.dumps(parts, sort_keys=True).encode()).hexdigest()[:12]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for d in ("photos", "thumbs", "posters", "video"):
        (ASSETS / d).mkdir(parents=True, exist_ok=True)
    stamps = json.loads(STAMPS.read_text()) if STAMPS.exists() else {}
    photos, videos = wanted()

    photo_jobs = []
    for stem, (master, q) in photos.items():
        key = stamp(q, THUMB_EDGE, THUMB_Q, PHOTO_FILTER_VERSION, Path(master).stat().st_mtime)
        if stamps.get(f"photo:{stem}") != key or not (ASSETS / "photos" / f"{stem}.jpg").exists():
            photo_jobs.append((stem, master, q)); stamps[f"photo:{stem}"] = key
    video_jobs = []
    for stem, (start, end, opts) in videos.items():
        key = stamp(start, end, opts, (SOURCE / "video" / f"{stem}.mp4").stat().st_mtime)
        if stamps.get(f"video:{stem}") != key or not (ASSETS / "video" / f"{stem}.mp4").exists():
            video_jobs.append((stem, start, end, opts)); stamps[f"video:{stem}"] = key

    keep = {f"photos/{s}.jpg" for s in photos} | {f"thumbs/{s}.jpg" for s in list(photos) + list(videos)} \
        | {f"video/{s}.mp4" for s in videos} | {f"posters/{s}.jpg" for s in videos}
    stale = [p for d in ("photos", "thumbs", "posters", "video") for p in (ASSETS / d).iterdir()
             if f"{d}/{p.name}" not in keep]
    print(f"{len(photo_jobs)} photos and {len(video_jobs)} videos to build, {len(stale)} stale files")
    if args.check:
        return
    for p in stale:
        p.unlink()
    with ProcessPoolExecutor(6) as pool:
        for i, _ in enumerate(pool.map(make_photo, photo_jobs), 1):
            if i % 50 == 0 or i == len(photo_jobs):
                print(f"photos {i}/{len(photo_jobs)}", flush=True)
    with ProcessPoolExecutor(3) as pool:
        for i, stem in enumerate(pool.map(make_video, video_jobs), 1):
            print(f"video {i}/{len(video_jobs)} {stem}", flush=True)
    STAMPS.write_text(json.dumps(stamps, indent=1, sort_keys=True) + "\n")
    size = sum(p.stat().st_size for p in ASSETS.rglob("*") if p.is_file())
    print(f"ASSETS {size / 2**20:.0f} MiB")


if __name__ == "__main__":
    main()
