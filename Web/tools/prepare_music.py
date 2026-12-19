#!/usr/bin/env python3
"""Trim the chosen clips of the local recordings (Source/music) into Web/assets/music.

AAC 128 kbit/s stereo with short fades at both ends, so a clip never starts
or stops with a click; longer musical fade-ins ("fadeIn") happen in the player.
Run after build_manifest.py.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "Web"
OUT = WEB / "assets/music"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    music = json.loads((WEB / "manifest.json").read_text())["music"]
    keep = set()
    for song in music:
        target = WEB / song["file"]
        keep.add(target.name)
        start, end = song["clip"]
        length = end - start
        tmp = target.with_suffix(".tmp.m4a")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(start), "-t", str(length),
                        "-i", str(ROOT / "Source/music" / f"{song['sourceId']}.m4a"),
                        "-af", f"afade=t=in:d=0.05,afade=t=out:st={length - 2}:d=2",  # 50 ms: no click, keeps the first word
                        "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(tmp)], check=True)
        tmp.rename(target)
        print(f"{target.name}: {int(length) // 60}:{int(length) % 60:02d}  {target.stat().st_size / 2**20:.1f} MiB", flush=True)
    for stale in OUT.iterdir():
        if stale.name not in keep:
            stale.unlink()


if __name__ == "__main__":
    main()
