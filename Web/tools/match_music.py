#!/usr/bin/env python3
"""Match each music segment to the frames it plays under.

For every cue in the manifest, slide the clip's start through the recording
and score how well the music's loudness follows the frames' energy (riding and
action clips high, faces and quiet scenes low) and how loud it is under the
hero frames (4★ and up). Also reports where a hand-off would fade across a
video clip. Advisory: the chosen numbers go into MUSIC in build_manifest.py.

    .venv/bin/python Web/tools/match_music.py
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "Web"
SR = 8000
# Clips that move fast or ride; calm clips are slow pans, lakes and musicians.
ACTION_VIDEOS = {"DSCF8236", "IMG_6220", "IMG_6236", "IMG_6267", "DSCF8917", "IMG_6294", "DSCF9260",
                 "IMG_6458", "DSCF9536", "IMG_6508", "IMG_6708", "IMG_6709", "IMG_6694",
                 "d9e2e917-2f81-4222-9e48-02bc3c81a61a", "DSCF9846", "IMG_6767", "IMG_6347", "DSCF8396"}
CALM_VIDEOS = {"IMG_6637", "DSCF9318", "IMG_6786", "DSCF8767", "IMG_6400", "IMG_6166"}
FIXED_START = {"jh6bizGy0GM": 14}  # the owner asked for the Shiva hymn from 0:14


def loudness(source_id: str) -> np.ndarray:
    """Loudness per second, smoothed over 6 s, scaled 0..1 within the track."""
    cache = ROOT / "Source/music" / f"{source_id}.loud.npy"
    if cache.exists():
        return np.load(cache)
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-t", "1200", "-i", str(ROOT / "Source/music" / f"{source_id}.m4a"),
                          "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
    n = len(x) // SR
    db = 20 * np.log10(np.sqrt((x[:n * SR].reshape(n, SR) ** 2).mean(1)) + 1e-6)
    smooth = np.convolve(db, np.ones(6) / 6, mode="same")
    lo, hi = np.percentile(smooth, 5), np.percentile(smooth, 98)
    curve = np.clip((smooth - lo) / max(1e-6, hi - lo), 0, 1)
    np.save(cache, curve)
    return curve


def energy(slide: dict) -> float:
    if slide["kind"] in ("opening", "closing", "map"):
        return 0.5
    if slide["kind"] == "video":
        return 0.9 if slide["id"] in ACTION_VIDEOS else 0.35 if slide["id"] in CALM_VIDEOS else 0.6
    if slide["kind"] == "pair":
        return 0.4
    mode = (slide.get("motion") or {}).get("mode")
    return 0.35 if mode in ("face", "person") else 0.6 if mode == "pan" else 0.5


def main() -> None:
    manifest = json.loads((WEB / "manifest.json").read_text())
    slides, music, cues = manifest["slides"], manifest["music"], manifest["musicCues"]
    starts = np.cumsum([0] + [s["duration"] for s in slides])
    fmt = lambda s: f"{int(s // 60)}:{int(s % 60):02d}"
    for n, cue in enumerate(cues):
        song = music[cue["track"]]
        first = cue["index"]
        last = cues[n + 1]["index"] if n + 1 < len(cues) else len(slides)
        seg = slides[first:last]
        t0 = starts[first]
        times = [starts[i] - t0 for i in range(first, last)]
        length = starts[last] - t0 + 4  # lead-in of the next cue's crossfade
        e = np.array([energy(s) for s in seg]); w = np.array([s["duration"] for s in seg])
        hero = np.array([1.0 if s.get("rating", 3) >= 4 and s["kind"] != "opening" else 0.0 for s in seg])
        curve = loudness(song["sourceId"])
        options = [FIXED_START[song["sourceId"]]] if song["sourceId"] in FIXED_START else \
            range(0, max(1, int(len(curve) - length)), 5)
        best = None
        for start in options:
            level = np.array([curve[min(len(curve) - 1, int(start + t + d / 2))] for t, d in zip(times, w)])
            follow = np.sum(w * (level - level.mean()) * (e - e.mean())) / w.sum()
            score = follow + 0.15 * (np.sum(hero * level) / max(1, hero.sum())) + 0.05 * level.mean()
            if best is None or score > best[0]:
                best = (score, start, level)
        _, start, level = best
        current = song["clip"][0]
        fade = [slides[i]["id"] for i in range(max(0, first - 2), first) if slides[i]["kind"] == "video"]
        heroes = [(s["id"], round(float(l), 2)) for s, l, h in zip(seg, level, hero) if h]
        print(f"{song['title'][:30]:30s} @{fmt(t0)} for {fmt(length)} (stage energy {np.average(e, weights=w):.2f}) "
              f"best start {fmt(start)} (now {fmt(current)}), needs to {fmt(start + length)} of {fmt(len(curve))}"
              + (f"  ⚠ fades across clip(s) {fade}" if fade else ""))
        print(f"    loudness under heroes: {heroes[:8]}")


if __name__ == "__main__":
    main()
