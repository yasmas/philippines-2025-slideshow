#!/usr/bin/env python3
"""Drive real Safari through safaridriver (Develop → Allow Remote Automation).

Start the driver first:  safaridriver -p 4444
Then:  python3 Web/tools/safari_check.py shots OUT_DIR [mode] FRAME...
       python3 Web/tools/safari_check.py videos [mode]      # play every video slide
       python3 Web/tools/safari_check.py run [mode] SECONDS  # watch unattended playback
The Play button is pressed with a real WebDriver click (a user gesture);
slides then advance by the show's own timer or by script clicks, like the timer.
"""
from __future__ import annotations

import base64
import os
import json
import sys
import time
import urllib.request
from pathlib import Path

DRIVER = "http://localhost:4444"
SITE = os.environ.get("SLIDESHOW_SITE", "http://127.0.0.1:8753/")


def call(method: str, path: str, body: dict | None = None) -> dict:
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(DRIVER + path, data=data, method=method,
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.loads(response.read() or b"{}")


class Safari:
    def __init__(self) -> None:
        self.id = call("POST", "/session", {"capabilities": {"alwaysMatch": {"browserName": "safari"}}})["value"]["sessionId"]
        call("POST", f"/session/{self.id}/window/rect", {"x": 0, "y": 0, "width": 1600, "height": 1000})

    def go(self, url: str) -> None:
        call("POST", f"/session/{self.id}/url", {"url": url})

    def js(self, script: str, *args):
        return call("POST", f"/session/{self.id}/execute/sync", {"script": script, "args": list(args)})["value"]

    def click(self, css: str) -> None:
        """A real pointer press and release on the element (a user gesture)."""
        element = call("POST", f"/session/{self.id}/element", {"using": "css selector", "value": css})["value"]
        ref = element[next(iter(element))]
        call("POST", f"/session/{self.id}/actions", {"actions": [{"type": "pointer", "id": "mouse",
            "parameters": {"pointerType": "mouse"}, "actions": [
                {"type": "pointerMove", "origin": {"element-6066-11e4-a52e-4f735466cecf": ref}, "x": 0, "y": 0},
                {"type": "pointerDown", "button": 0}, {"type": "pause", "duration": 60},
                {"type": "pointerUp", "button": 0}]}]})
        call("DELETE", f"/session/{self.id}/actions")

    def element_click(self, css: str) -> None:
        element = call("POST", f"/session/{self.id}/element", {"using": "css selector", "value": css})["value"]
        call("POST", f"/session/{self.id}/element/{element[next(iter(element))]}/click", {})

    def shot(self, path: Path) -> None:
        path.write_bytes(base64.b64decode(call("GET", f"/session/{self.id}/screenshot")["value"]))

    def quit(self) -> None:
        call("DELETE", f"/session/{self.id}")


def wait_images(safari: Safari, timeout: float = 15) -> None:
    end = time.time() + timeout
    while time.time() < end:
        if safari.js("return [...document.querySelectorAll('.media-frame img')].every(i => i.complete && i.naturalWidth > 0)"):
            return
        time.sleep(0.3)


def press_play(safari: Safari) -> None:
    # In a fresh automation window the first press is often swallowed by
    # window activation (no event reaches the page), so press again after a wait.
    for _ in range(4):
        safari.element_click("#playBtn")
        for _ in range(20):
            time.sleep(0.25)
            if safari.js("return __show.state.playing"):
                return
    raise AssertionError("show is not playing after Play")


def shots(out: Path, mode: str, frames: list[int]) -> None:
    out.mkdir(parents=True, exist_ok=True)
    safari = Safari()
    try:
        for frame in frames:
            safari.go(f"{SITE}?mode={mode}&frame={frame}&t={time.time()}")
            time.sleep(1.0); wait_images(safari); time.sleep(0.6)
            safari.shot(out / f"{mode}-{frame:03d}.png")
            print("shot", frame, flush=True)
    finally:
        safari.quit()


def videos(mode: str) -> None:
    safari = Safari()
    failures = []
    try:
        safari.go(f"{SITE}?mode={mode}&t={time.time()}")
        time.sleep(2)
        indices = safari.js("return __show.playlist.slides.map((s,i)=>s.kind==='video'?i:-1).filter(i=>i>=0)")
        press_play(safari)  # the real gesture unlocks the pooled video elements
        for index in indices:
            safari.js("__show.show(arguments[0])", index)
            ok = False
            for _ in range(40):
                time.sleep(0.25)
                status = safari.js("""const v=__show.state.video; const p=document.querySelector('.slide-layer:last-child .video-poster');
                  return {playing:__show.state.playing, pending:__show.state.pendingIndex, idx:__show.state.index,
                    v: v ? {t:v.currentTime, paused:v.paused, muted:v.muted, rs:v.readyState, poster: p ? !p.hidden : null} : null}""")
                v = status and status["v"]
                if v and v["t"] > 0.6 and not v["paused"] and v["poster"] is False:
                    ok = True
                    break
            sid = safari.js("return __show.playlist.slides[arguments[0]].id", index)
            print(f"{'OK ' if ok else 'FAIL'} {index:3d} {sid} {status}", flush=True)
            if not ok:
                failures.append(sid)
    finally:
        safari.quit()
    print("FAILURES:", failures or "none")


def run(mode: str, seconds: float) -> None:
    safari = Safari()
    try:
        safari.go(f"{SITE}?mode={mode}&t={time.time()}")
        time.sleep(2)
        press_play(safari)
        end = time.time() + seconds
        last = None
        while time.time() < end:
            status = safari.js("""const s=__show.state; return {i:s.index, playing:s.playing, video: s.video ? {t:+s.video.currentTime.toFixed(1), muted:s.video.muted, paused:s.video.paused} : null,
              layers: document.querySelectorAll('#stage .slide-layer').length, loading: !document.getElementById('loadingNote').hidden}""")
            if status != last:
                print(json.dumps(status), flush=True)
                last = status
            time.sleep(0.5)
    finally:
        safari.quit()


AUDIO = """const a=[...document.querySelectorAll('audio')].map(x=>({src:(x.currentSrc||'').split('/').pop(), t:+x.currentTime.toFixed(1), vol:+x.volume.toFixed(2), paused:x.paused, muted:x.muted}));
  const s=__show.state; return {i:s.index, track:s.track, ducked:s.ducked, incoming: s.incoming && s.incoming.cue.track, audio:a,
  video: s.video ? {muted:s.video.muted, paused:s.video.paused, vol:s.video.volume} : null}"""


def music(mode: str) -> None:
    safari = Safari()
    problems = []
    try:
        safari.go(f"{SITE}?mode={mode}&t={time.time()}")
        time.sleep(2)
        press_play(safari)
        time.sleep(4)
        start = safari.js(AUDIO)
        print("start", json.dumps(start), flush=True)
        if start["track"] != 0 or not any(not a["paused"] and a["vol"] > 0.3 for a in start["audio"]):
            problems.append("opening track not audible")
        cues = safari.js("return __show.playlist.musicCues.map(c=>({track:c.track,index:c.index}))")
        for cue in cues[1:]:
            safari.js("__show.show(arguments[0])", max(1, cue["index"] - 2))
            seen_tracks = set()
            for _ in range(60):
                time.sleep(0.5)
                status = safari.js(AUDIO)
                seen_tracks.add(status["track"])
                if status["i"] > cue["index"]:
                    break
            playing = [a for a in status["audio"] if not a["paused"]]
            ok = status["track"] == cue["track"] and len(playing) == 1 and playing[0]["vol"] > 0.2
            print(f"{'OK ' if ok else 'BAD'} cue track {cue['track']} @ {cue['index']}: {json.dumps(status)}", flush=True)
            if not ok:
                problems.append(f"cue {cue['track']}")
        # A clip whose own sound leads must silence the music while it plays.
        lead = safari.js("return __show.playlist.slides.findIndex(s=>s.kind==='video'&&s.soundLeads)")
        safari.js("__show.show(arguments[0])", lead)
        for _ in range(30):
            time.sleep(0.5)
            status = safari.js(AUDIO)
            if status["video"] and not status["video"]["paused"]:
                time.sleep(1); status = safari.js(AUDIO); break
        music_vol = max([a["vol"] for a in status["audio"] if not a["paused"]] or [0])
        ok = status["ducked"] and music_vol == 0 and not status["video"]["muted"]
        print(f"{'OK ' if ok else 'BAD'} sound-lead clip {lead}: {json.dumps(status)}", flush=True)
        if not ok:
            problems.append("ducking")
        safari.js("__show.pause()"); time.sleep(0.5)
        paused = safari.js(AUDIO)
        if any(not a["paused"] for a in paused["audio"]) or (paused["video"] and not paused["video"]["paused"]):
            problems.append("audio kept playing after pause")
        print("after pause", json.dumps(paused))
    finally:
        safari.quit()
    print("PROBLEMS:", problems or "none")


if __name__ == "__main__":
    command = sys.argv[1]
    if command == "shots":
        shots(Path(sys.argv[2]), sys.argv[3], [int(x) for x in sys.argv[4:]])
    elif command == "videos":
        videos(sys.argv[2] if len(sys.argv) > 2 else "quick")
    elif command == "music":
        music(sys.argv[2] if len(sys.argv) > 2 else "quick")
    elif command == "run":
        run(sys.argv[2], float(sys.argv[3]))
