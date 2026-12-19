#!/usr/bin/env python3
"""Music coverage in both shows: each track must last until the next one takes
over (no silence), and no section should run far past 3–4 minutes.
Mirrors playback_plan.js. Run after build_manifest.py:
    .venv/bin/python Web/tools/check_music.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

WEB = Path(__file__).resolve().parents[1]


def plan(trip: dict, mode: str) -> tuple[list[dict], list[dict]]:
    quick = mode == "quick"
    slides = []
    for i, s in enumerate(trip["slides"]):
        if quick and s["kind"] not in ("map", "credits", "closing") and not s.get("fixed"):
            if s["kind"] == "pair":
                items = [x for x in s["items"] if x.get("rating", 3) >= 3]
                if not items:
                    continue
                if len(items) == 1:
                    s = {**s, **items[0], "kind": "photo", "duration": max(3.5, s["duration"] - 1.5)}
            elif s.get("rating", 3) < 3 or s.get("fullOnly"):
                continue
        slides.append({**s, "originalIndex": i})
    cues = []
    for cue in trip["musicCues"]:
        if quick and cue.get("fullOnly"):
            continue
        index = next((k for k, s in enumerate(slides) if s["originalIndex"] >= cue["index"]), len(slides) - 1)
        cues.append({**cue, "index": index})
    return slides, cues


def main() -> int:
    trip = json.loads((WEB / "manifest.json").read_text())
    bad = 0
    for mode in ("full", "quick"):
        slides, cues = plan(trip, mode)
        total = sum(s["duration"] for s in slides)
        print(f"{mode.upper()}: {len(slides)} slides, {total / 60:.1f} min")
        for k, cue in enumerate(cues):
            end = cues[k + 1]["index"] if k + 1 < len(cues) else len(slides)
            # The next track starts ~3 s before its cue; the outgoing one needs to last until then.
            need = sum(s["duration"] for s in slides[cue["index"]:end])
            song = trip["music"][cue["track"]]
            have = song["maxPlay"]
            last = k + 1 == len(cues)
            flag = "OK" if need <= have or last else "GAP"
            if flag == "GAP":
                bad += 1
            print(f"  {song['title'][:34]:34} at {cue['index'] + 1:4}  plays {need / 60:4.1f} of {have / 60:4.1f} min  {flag}"
                  + ("  (last track loops)" if last and need > have else ""))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
