#!/usr/bin/env python3
"""Chronological order of every source file, from the local metadata dump.

Every capture time is converted to Philippine time (+08:00). The Fuji X-T5
was left on US Pacific time but recorded its offset (-07:00), so the
conversion is exact; the iPhone already wrote +08:00.
The videos lost their capture dates on export, so each one follows the
photo from the same camera with the nearest lower sequence number. The
iPhone's PC000xxx clips carry no number that matches its photos and are
placed by their pictured scene (VIDEO_AFTER_MANUAL).
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "Source"
PHT = timezone(timedelta(hours=8))
# MP4 exports cannot carry a star rating; the owner's picks (2026-12-17).
VIDEO_3_STAR = set("""
IMG_2707 IMG_2759 IMG_2816 PC000290 PC000303 PC000318 PC000333 PC000369 WA_dance
DSCF6795 DSCF7444 DSCF7528 DSCF7552 DSCF7940
""".split())
VIDEO_DEFAULT_RATING = 2
# Files whose capture time has no zone. IMG_3303 (no GPS, no offset) carries
# US Pacific time: its file number puts it after IMG_3297 (25 Dec 10:26), and
# 24 Dec 18:51 at -08:00 is 25 Dec 10:51 in the Philippines.
OFFSET_OVERRIDE = {"IMG_3303": "-08:00"}
# Re-shared files (WhatsApp) have unsafe, meaningless names: file stem -> short stem.
STEM_ALIAS = {
    "WhatsApp Image 2026-12-18 at 20.51.11 (3)": "WA_party",
    "WhatsApp Video 2026-12-18 at 20.51.24": "WA_dance",
}
# WhatsApp strips capture times; estimated (Philippine time) from the pictured scene.
# WA_party: the pavilion party on 24 Dec, in the afternoon gap between IMG_3259
# (12:21, same outfits) and the Noche Buena dinner IMG_3271 (21:13).
TIME_OVERRIDE = {"WA_party": "2025:12:24 15:00:00"}


def file_stem(name: str) -> str:
    stem = Path(name).stem
    return STEM_ALIAS.get(stem, stem)


# Clips with no usable sequence position: clip file -> the file it follows.
VIDEO_AFTER_MANUAL: dict[str, str] = {}


def local_time(item: dict) -> str:
    """Capture time in Philippine time as 'YYYY:MM:DD HH:MM:SS' ('' if unknown)."""
    if file_stem(item["FileName"]) in TIME_OVERRIDE:
        return TIME_OVERRIDE[file_stem(item["FileName"])]
    raw = item.get("DateTimeOriginal")
    if not raw or not isinstance(raw, str):
        return ""
    stamp = datetime.strptime(raw[:19], "%Y:%m:%d %H:%M:%S")
    offset = OFFSET_OVERRIDE.get(Path(item["FileName"]).stem) or item.get("OffsetTimeOriginal")
    if isinstance(offset, str) and re.fullmatch(r"[+-]\d\d:\d\d", offset):
        sign = 1 if offset[0] == "+" else -1
        tz = timezone(sign * timedelta(hours=int(offset[1:3]), minutes=int(offset[4:6])))
        stamp = stamp.replace(tzinfo=tz).astimezone(PHT).replace(tzinfo=None)
    return stamp.strftime("%Y:%m:%d %H:%M:%S")


def load() -> list[dict]:
    items = json.loads((SOURCE / "metadata.json").read_text())
    photo_stems = {file_stem(x["FileName"]) for x in items
                   if not x["FileName"].lower().endswith((".mp4", ".mov"))}
    for item in items:
        name = item["FileName"]
        item["kind"] = "video" if name.lower().endswith((".mp4", ".mov")) else "photo"
        stem = file_stem(name)
        # A clip sharing a photo's name (a Live Photo's movie) is stored as stem_v.
        item["stem"] = stem + "_v" if item["kind"] == "video" and stem in photo_stems else stem
        item["folder"] = item["Directory"].lstrip("./")
        if item["kind"] == "video":
            rating = 3 if stem in VIDEO_3_STAR else VIDEO_DEFAULT_RATING
            item["rating"], item["rated"] = rating, True
        else:
            rating = item.get("Rating")
            item["rating"] = rating if rating in (1, 2, 3, 4, 5) else 3
            item["rated"] = rating in (1, 2, 3, 4, 5)
        item["DateTimeOriginal"] = local_time(item) if item["kind"] == "photo" else ""
        keywords = []
        for key in ("Subject", "Keywords", "HierarchicalSubject"):
            value = item.get(key) or []
            keywords += value if isinstance(value, list) else [value]
        item["keywords"] = sorted({str(k) for k in keywords})
    return items


def sequence(stem: str) -> tuple[str, int] | None:
    match = re.fullmatch(r"(DSCF|IMG_)(\d+)(?:_v)?", stem)
    return (match.group(1), int(match.group(2))) if match else None


def ordered(items: list[dict]) -> list[dict]:
    photos = sorted((x for x in items if x["kind"] == "photo" and x.get("DateTimeOriginal")),
                    key=lambda x: (x["DateTimeOriginal"], x["FileName"]))
    order = list(photos)
    clips = sorted((x for x in items if x["kind"] == "video"), key=lambda x: x["FileName"])
    # Manually placed clips go last, in the order listed, so one may follow another.
    manual = list(VIDEO_AFTER_MANUAL)
    clips.sort(key=lambda x: manual.index(x["FileName"]) + 1 if x["FileName"] in manual else 0)
    for clip in clips:
        anchor = VIDEO_AFTER_MANUAL.get(clip["FileName"])
        if anchor is None:
            seq = sequence(clip["stem"])
            if seq is None:
                print(f"note: {clip['FileName']} is not placed yet (add it to VIDEO_AFTER_MANUAL)")
                continue
            prefix, number = seq
            candidates = [x for x in order if (s := sequence(x["stem"])) and s[0] == prefix and s[1] <= number
                          and x is not clip and (x["kind"] == "photo" or s[1] < number)]
            if not candidates:  # before the camera's first photo: the very start
                clip["date"] = ""
                order.insert(0, clip)
                continue
            anchor_item = max(candidates, key=lambda x: sequence(x["stem"])[1])
        else:
            anchor_item = next(x for x in order if x["FileName"] == anchor)
        position = order.index(anchor_item) + 1
        # Keep consecutive clips after the same photo in sequence order.
        while position < len(order) and order[position]["kind"] == "video" and \
                sequence(order[position]["stem"]) and sequence(clip["stem"]) and \
                sequence(order[position]["stem"]) < sequence(clip["stem"]):
            position += 1
        clip["date"] = anchor_item.get("DateTimeOriginal") or anchor_item.get("date", "")
        order.insert(position, clip)
    for x in order:
        x.setdefault("date", x.get("DateTimeOriginal", ""))
    return order


if __name__ == "__main__":
    for i, x in enumerate(ordered(load())):
        print(i, x["date"], x["FileName"], x["rating"], x["folder"])
