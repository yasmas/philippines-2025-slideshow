#!/usr/bin/env python3
"""Review sheets: every source file in timeline order, labelled with
index, name, rating and time. Usage: contact_sheets.py OUTPUT_DIR"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).parent))
import timeline  # noqa: E402

COLS, ROWS, CELL, LABEL = 6, 5, 320, 34


def main() -> None:
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    order = timeline.ordered(timeline.load())
    font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 15)
    per = COLS * ROWS
    for sheet in range(0, len(order), per):
        canvas = Image.new("RGB", (COLS * CELL, ROWS * (CELL + LABEL)), "#222")
        draw = ImageDraw.Draw(canvas)
        for k, item in enumerate(order[sheet:sheet + per]):
            x, y = (k % COLS) * CELL, (k // COLS) * (CELL + LABEL)
            thumb = timeline.SOURCE / "thumbs" / (item["stem"] + ".jpg")
            if item["FileName"].endswith(".png"):
                thumb = timeline.SOURCE / "photos" / item["FileName"]
            with Image.open(thumb) as im:
                im = im.convert("RGB"); im.thumbnail((CELL - 6, CELL - 6))
                canvas.paste(im, (x + (CELL - im.width) // 2, y + (CELL - im.height) // 2))
            color = {1: "#f55", 2: "#f95", 3: "#ddd", 4: "#7f7", 5: "#5df"}[item["rating"]]
            tag = "VID " if item["kind"] == "video" else ""
            dur = f" {item.get('Duration', 0):.0f}s" if item["kind"] == "video" else ""
            draw.text((x + 4, y + CELL), f"{sheet + k} {tag}{item['stem'][:12]} ★{item['rating']}{dur}", fill=color, font=font)
            draw.text((x + 4, y + CELL + 17), item["date"][5:16], fill="#aaa", font=font)
        canvas.save(out / f"sheet_{sheet // per:02d}.jpg", quality=80)
    print(f"{len(order)} items, {(len(order) + per - 1) // per} sheets")


if __name__ == "__main__":
    main()
