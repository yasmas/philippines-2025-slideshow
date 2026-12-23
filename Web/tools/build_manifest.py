#!/usr/bin/env python3
"""Build the show from the local masters' metadata and the editorial choices below.

Run from the project folder: .venv/bin/python Web/tools/build_manifest.py
Writes Web/manifest.json and Web/manifest.js (window.PH_TRIP).
Every slide keeps its star rating so the player can derive the Quick show.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import timeline  # noqa: E402

WEB = Path(__file__).resolve().parents[1]
SIZES = json.loads((timeline.SOURCE / "master_sizes.json").read_text())
MOTION = json.loads((WEB / "tools/motion_plan.json").read_text()) if (WEB / "tools/motion_plan.json").exists() else {}
ROUTE = json.loads((WEB / "tools/route_map.json").read_text())

# The landing clip opens the show, with the welcome title beneath it.
OPENING = "IMG_2707"
OPENING_TITLE = ("Welcome to the Philippines", "December 2025")

# The iPhone's PC000xxx clips carry no capture time; each follows the file it
# was filmed with (matched by scene, clothes and place).
timeline.VIDEO_AFTER_MANUAL.update({
    "PC000281.mp4": "IMG_2814.avif",   # Boracay island hopping, the outrigger with the yellow canopy
    "PC000290.mp4": "DSCF6642.mp4",    # White Beach at sunset, paraw sails, from the beach bar
    "PC000296.mp4": "IMG_3097.avif",   # breakfast on the beach front, 22 Dec
    "PC000295.mp4": "IMG_3097.avif",   # rain on White Beach, the same breakfast
    "IMG_3182.mp4": "DSCF6851.avif",   # Caticlan runway: leaving Boracay
    "PC000303.mp4": "DSCF6854.avif",   # San Luis: the tricycle in the lane, 23 Dec
    "PC000307.mp4": "PC000303.mp4",    # ... and the ride
    "IMG_3203.mp4": "DSCF6984.avif",   # the rice fields, 23 Dec
    "PC000312.mp4": "IMG_3297.avif",   # dancing under the tent, Christmas morning
    "PC000318.mp4": "IMG_3339.avif",   # El Nido by motorbike
    "PC000323.mp4": "IMG_3355.avif",   # the view from the zipline
    "PC000333.mp4": "IMG_3459.avif",   # wading out to the boat
    "PC000343.mp4": "IMG_3515.avif",   # dirt-track riding
    "PC000345.mp4": "PC000343.mp4",
    "PC000353.mp4": "DSCF7764.avif",   # a plane landing over Lio beach
    "PC000357.mp4": "DSCF7910.avif",   # Sabang: rain in town
    "PC000358.mp4": "PC000357.mp4",
    "PC000359.mp4": "PC000358.mp4",
    "PC000365.mp4": "DSCF7922.avif",   # the resort walkway in the rain
    "PC000369.mp4": "DSCF7940.mp4",    # the boat to the Underground River
    "PC000381.mp4": "DSCF8014.avif",   # inside the Underground River
    "PC000372.mp4": "DSCF8021.mp4",    # macaques at the river entrance
    # WhatsApp re-shares (no capture time): the dancing follows the party photo.
    "WhatsApp Video 2026-12-18 at 20.51.24.mp4": "WhatsApp Image 2026-12-18 at 20.51.11 (3).avif",
})

# Near-duplicates and weaker frames. Ratings still filter the Quick show.
OMIT = set("""
DSCF7475 PC000345 IMG_7800 IMG_3339
IMG_3048_v IMG_2807 DSCF6308 DSCF6522 DSCF6624 DSCF6824
DSCF6861 DSCF6973 IMG_3238 DSCF7049 DSCF7071 DSCF7175 IMG_3260 DSCF7232 DSCF7261 DSCF7263
DSCF7295 DSCF7423 DSCF7516 DSCF7540 DSCF7720 DSCF7874
DSCF7897 DSCF7924 DSCF7935 DSCF8041 DSCF8212
""".split())

# The iPhone photos were never rated (all 2★): the moments that belong in Quick.
QUICK_TOO = set("""
PC000381 DSCF8021
IMG_2737 IMG_2780 IMG_2841 IMG_2870 IMG_2872 IMG_3141 IMG_3157 IMG_3252 IMG_3253 IMG_3271 IMG_3303
IMG_3287 IMG_3355 IMG_3439 IMG_3459 IMG_3515 IMG_3557 IMG_3593 IMG_3646
""".split()) | set("""
DSCF6271 DSCF6303 DSCF6341 DSCF6471 DSCF6487 DSCF6495 DSCF6551
DSCF6620 DSCF6622 DSCF6652 DSCF6761 IMG_3048
DSCF6860 DSCF6892 DSCF6894 DSCF6917 DSCF6985 DSCF7013 DSCF7045 DSCF7057 DSCF7065 DSCF7074
DSCF7080 DSCF7091 DSCF7184 DSCF7202 DSCF7231 DSCF7233 DSCF7251 IMG_3281
""".split())  # thin chapters in Quick (Manila, San Luis): the owner's 2★ picks promoted
# Clips shown only in the Full show beyond the rating rule (none yet).
VIDEO_FULL_ONLY: set[str] = set()

# Small reorderings within a place: (stem to move, stem it goes before).
MOVE_BEFORE: list[tuple[str, str]] = [
    ("IMG_2722", "IMG_2725"),  # the Taipei layover stays before Manila
    ("DSCF8021", "DSCF7950"),  # the macaque clips, with the macaque photos at the river entrance
    ("PC000372", "DSCF7950"),
    ("DSCF7463", "DSCF7481"),  # the last sunset frame, just before dinner
]

# Related portraits that share the screen (first stem, second stem).
PORTRAIT_PAIRS = [
    ("DSCF6687", "DSCF6701"),  # Boracay: the rice-sack nap and the wok
    ("IMG_3259", "IMG_3261"),  # San Luis: pouring for the lolos
    ("IMG_3355", "DSCF7377"),  # El Nido: zipline harness and the swings
    ("DSCF8281", "DSCF8289"),  # Sabang: shh, and the hula hoop
]

# Chapters: first stem -> (title, subtitle, map place key).
CHAPTERS = {
    "IMG_2725": ("Manila", "Intramuros, Binondo and the Pasig by night", "manila"),
    "IMG_2780": ("Boracay", "White Beach, island hopping and sails at sunset", "boracay"),
    "DSCF6852": ("San Luis", "Christmas in Pampanga", "sanluis"),
    "DSCF7289": ("El Nido", "Limestone islands of Bacuit Bay", "elnido"),
    "IMG_3560": ("Sabang", "The Underground River and the quiet coast", "sabang"),
}
TITLE_AT: dict[str, str] = {}

# Captions only where they add context or a fact.
CAPTIONS = {
    "IMG_2722": "Layover in Taipei — dumplings first 🥟",
    "DSCF6271": "Fort Santiago — the Spanish citadel of Intramuros",
    "DSCF6485": "Binondo, founded 1594 — the world's oldest Chinatown",
    "DSCF6501": "The Manila Central Post Office on the Pasig",
    "DSCF6551": "Jones Bridge, lit up for the night",
    "IMG_2780": "Ferry from Caticlan to Boracay",
    "DSCF6620": "Fresh coconuts, delivered by canoe 🥥",
    "DSCF6638": "Paraw sailboats — Boracay's sunset ritual",
    "IMG_3271": "Noche Buena — Christmas Eve, Filipino style 🎄",
    "DSCF6948": "“Salamat” — thank you",
    "DSCF7484": "El Nido town on Bacuit Bay",
    "PC000353": "Planes land right over Lio Beach ✈️",
    "IMG_3560": "The road south through Palawan",
    "DSCF7947": "Long-tailed macaques guard the river's entrance",
    # Placed by GPS: the beach stop 6.7 km east of the Big Lagoon, the kayaks at 11.1548 N, 119.3214 E.
    "DSCF7549": "Seven Commandos Beach, Bacuit Bay",
    "IMG_7768": "Kayaking the Big Lagoon, Miniloc Island",
    "WA_party": "Ronit and Yossi Anniversary 27 years",
    "IMG_7355": "Lighting the Hanukkah candles at the Chabad House, Boracay 🕎",
    "PC000318": "The crappy bike I rented for ₱100 🛵",
    "DSCF8164": "Philippine Parliament",
    "IMG_8062": "Back in Manila — Happy New Year 2026 🎆",
    "DSCF8209": "Every village has a hoop — basketball is the national passion 🏀",
    "DSCF8261": "The carabao, the Philippines' working water buffalo",
}

SIDE_ART_VERTICALS = 3

# Closing credits, shown before the final card; the music list is added by the player.
# A credit line is a name, or {"text": ..., "small": True} for a smaller line.
CREDITS = [
    ("The Travelers", ["Ronit & Yossi Maish"]),
    ("With", ["Gilad & Ivy Shamay", {"text": "Ashley, Angelo, Caryl & Edward", "small": True}]),
]

# People named on their own photo (a small tag inside the picture).
NAMES: dict[str, str] = {}
# A message that glides in and stops mid-screen, and exact holds (seconds).
FLYERS: dict[str, str] = {}
# Photos that stay still (a quick action series reads like a flip-book).
MOTION_OVERRIDE: dict[str, dict] = {stem: {"mode": "hold"} for stem in ("DSCF8213", "DSCF8217", "DSCF8232", "DSCF8235")}
HOLD: dict[str, float] = {
    "DSCF8209": 2.8,   # basketball caption: the 2★ default, no extra reading time
    "DSCF7947": 7.0,   # macaques at the river entrance: an exceptional photo
    "DSCF8164": 2.8,   # "Philippine Parliament": a short joke, no extra reading time
}
# Owner's extra seconds on top of the computed time (captioned or not).
EXTRA: dict[str, float] = {stem: 1.0 for stem in (  # the El Nido sunset, a beat longer
    "DSCF7395", "DSCF7398", "DSCF7404", "DSCF7407", "DSCF7427", "DSCF7454", "DSCF7464", "DSCF7466")}
READ_TIME = 2.0  # added to every captioned or name-tagged photo without its own HOLD

# Runs of the same subject move faster: a photo shot within RUN_GAP seconds of
# the previous kept photo (same chapter) holds RUN_HOLD instead of the base.
# 4★ and 5★ photos never take the run treatment: they always get their full time.
RUN_GAP = 90
RUN_HOLD = 1.8
# Breaks a run even inside the gap (a new subject).
RUN_BREAK: set[str] = {"DSCF7870"}  # 51 s after DSCF7855, but a different subject
# Never shortened as a run: each keeps its full time (the El Nido sunset, 26 Dec;
# the Boracay landscapes).
NO_RUN = set("""
DSCF7395 DSCF7398 DSCF7404 DSCF7407 DSCF7409 DSCF7412 DSCF7419 DSCF7427 DSCF7434
DSCF7452 DSCF7454 DSCF7459 DSCF7464 DSCF7466 DSCF7472 DSCF7474 DSCF7463
""".split()) | set("""
DSCF6575 DSCF6720 DSCF6734 DSCF6746 DSCF6761 DSCF6772 DSCF6783 DSCF6789
DSCF6742 IMG_7429
""".split())  # Boracay landscapes and sails, and the whole sunset stretch (slides 80-90)
# Chapters with no runs at all, except the flip-book series listed in RUN_KEEP.
NO_RUN_PLACES = {"sabang"}
RUN_KEEP = {"DSCF8213", "DSCF8217", "DSCF8232", "DSCF8235"}  # the basketball flip-book
# Joins a photo to the run before it even beyond the gap (the same subject).
RUN_JOIN = set("""
DSCF6310 DSCF6313 DSCF6746 DSCF6761 DSCF6772 DSCF6783 IMG_3029 DSCF6789 DSCF6791
DSCF7398 DSCF7404 DSCF7407 DSCF7412 DSCF7419 DSCF7427 DSCF7466 DSCF7472
DSCF8213 DSCF8217 DSCF8232 DSCF8235
""".split())

# Words spoken in a clip, shown when they are said: stem -> (English, Tagalog, seconds).
SPOKEN: dict[str, tuple[str, str, float]] = {}

# Video edits: stem -> (start trim seconds, end trim seconds). Long clips are
# capped (from the end) until the owner's review sets real trims.
VIDEO_TRIM: dict[str, tuple[float, float]] = {
    "PC000353": (0, 0),   # the whole landing over Lio Beach, uncut
}
VIDEO_CAP, VIDEO_CAP_RATED = 12.0, 15.0
# Clips heard over quieter music instead of silence: stem -> music level (0-1).
VIDEO_MUSIC_LEVEL: dict[str, float] = {
    "WA_dance": 0.0,   # the party's own live music and singing: the soundtrack steps aside
    "IMG_7555": 0.0,   # the same party, dancing outside to the live band
}
# Clips whose own sound matters more than any music.
VIDEO_SOUND_LEADS: set[str] = {"WA_dance", "IMG_7555"}

# Talking clips: the clip plays at full volume and the music drops to TALK_MUSIC,
# unless wind, waves or rain would drown the voices anyway (then the music covers
# them as usual). Decided from Apple's sound classifier (classify_sound.m ->
# sound_labels.json) over the part of each clip that plays: a clip "talks" when
# speech is confident in >= TALK_SHARE of its 1.5 s windows, and is "noisy" when
# wind/waves/water/rain are confident in >= NOISE_SHARE of them.
SOUND_LABELS = WEB / "tools" / "sound_labels.json"
TALK_MUSIC, TALK_SHARE, NOISE_SHARE = 0.33, 0.35, 0.5
NOISE_LABELS = {"wind", "wind_noise_microphone", "ocean", "sea_waves", "water", "rain", "raindrop"}
TALK_FORCE: set[str] = {"PC000303"}   # owner overrides, either way (PC000303: laughing on the motorcycle)
# Clip sound level under the music (default 0.3); 0 mutes the clip and the
# music plays on at full volume. For clips whose sound is just wind roar.
VIDEO_CLIP_VOLUME: dict[str, float] = {
    "DSCF7444": 0,   # El Nido sunset: muted, the music (Once Upon a Time in the West) carries it
    "DSCF6730": 0,     # Boracay beach, wind noise throughout
    "DSCF6608": 0.1,   # bangka ride, wind roar
    "IMG_2828": 0.1,   # bangka ride, wind roar
}
TALK_NEVER: set[str] = set()


ROAR_LABELS = {"wind", "wind_noise_microphone", "ocean", "sea_waves"}
ROAR_SHARE, ROAR_VOLUME = 0.5, 0.1


def roar_share(stem: str, start: float, duration: float) -> float:
    """Share of the played 1.5 s windows dominated by wind or wave roar."""
    labels = json.loads(SOUND_LABELS.read_text()) if SOUND_LABELS.exists() else {}
    windows = [w for w in labels.get(stem, []) if isinstance(w, dict) and start - 0.5 <= w["t"] <= start + duration]
    if not windows:
        return 0.0
    return sum(any(w["c"].get(k, 0) > 0.5 for k in ROAR_LABELS) for w in windows) / len(windows)


def sound_profile(stem: str, start: float, duration: float) -> tuple[float, float]:
    """(speech share, wind/wave/rain share) of the clip's played windows."""
    labels = json.loads(SOUND_LABELS.read_text()) if SOUND_LABELS.exists() else {}
    windows = [w for w in labels.get(stem, []) if isinstance(w, dict) and start - 0.5 <= w["t"] <= start + duration]
    if not windows:
        return 0.0, 0.0
    talk = sum(w["c"].get("speech", 0) > 0.5 for w in windows) / len(windows)
    noise = sum(any(w["c"].get(k, 0) > 0.5 for k in NOISE_LABELS) for w in windows) / len(windows)
    return talk, noise

# Music in play order: a clip of a local recording in Source/music (the
# owner's YouTube playlist, native AAC). "at" is the slide where it takes over.
# Short facts that roll up one by one in the bottom-right corner, over the
# photos and videos (which stay untouched), starting at the "start" slide in
# either show. Sources: UNESCO/IUCN, Wikipedia.
TICKERS = [
    {"start": "DSCF7951", "end": "DSCF8025", "label": "The Underground River", "lines": [
        "8.2 km long — one of the world's longest",
        "Carved by rain dissolving the limestone",
        "Home to 8 species of bats and swiftlets",
        "Flows straight into the sea · UNESCO site",
    ]},
]

# Rules from the owner: skip intros (start where the fun begins), don't
# linger on any one song, and every chapter starts a new song.
MUSIC: list[dict] = [
    # The landing, the route and Manila by day, up to the talking clip (frame 16):
    # the groove from 0:22.12 (in the gap just before a word; the spoken intro skipped), timed so the breakdown at 1:33 lands on frame 17.
    {"id": "OPf0YbXqDm0", "clip": (22.12, 97), "title": "Uptown Funk", "artist": "Mark Ronson ft. Bruno Mars",
     "at": "IMG_2707", "name": "01-uptown-funk"},
    # Manila's streets, Binondo and the Pasig by night: straight into the hook.
    {"id": "ekr2nIex040", "clip": (5.5, 72), "title": "APT.", "artist": "ROSÉ & Bruno Mars",
     "at": "DSCF6336", "name": "02-apt"},
    # Boracay: the ferry, the bangka and island hopping; from the beat at 0:12.
    {"id": "eVli-tstM5E", "clip": (12, 145), "title": "Espresso", "artist": "Sabrina Carpenter",
     "at": "IMG_2780", "name": "03-espresso"},
    # Boracay from the green coast before sunset: the paraw sails, the night and
    # the last morning. From the first verse (the intro skipped).
    {"id": "kPa7bsKwL-c", "clip": (8.5, 232), "title": "Die With a Smile", "artist": "Lady Gaga & Bruno Mars",
     "at": "DSCF6626", "name": "04-die-with-a-smile"},
    # San Luis, Christmas in Pampanga: from where the beat drops (0:51), the slow intro skipped.
    {"id": "yXQViqx6GMY", "clip": (50.5, 200), "title": "All I Want for Christmas Is You", "artist": "Mariah Carey",
     "at": "DSCF6852", "name": "06-all-i-want-for-christmas"},
    {"id": "jaCxgxTScjc", "clip": (1, 160), "fadeIn": 1, "title": "Pure", "artist": "Sienna Spiro",
     "at": "DSCF7080", "name": "07-pure"},
    # El Nido: town, viewpoints, the zipline and the swings: from the big swell (1:08), ends before the applause.
    {"id": "lko-lP4FXQs", "clip": (67.5, 232), "title": "Love Story", "artist": "HAUSER & LoLa Astanova",
     "at": "DSCF7289", "name": "08-love-story"},
    # Only the surreal sunset at Las Cabañas: a few seconds before the voice (0:48), through the peak.
    {"id": "6Itk4wnhuvQ", "clip": (42, 122), "fadeIn": 2, "title": "Once Upon a Time in the West",
     "artist": "Benedetta Caretta & Marc André", "at": "DSCF7404", "name": "09-once-upon-a-time-in-the-west"},
    # Dinner and island hopping on Bacuit Bay: Malèna from the medley (12:41).
    {"id": "xWIjxNdyiTI", "clip": (760.5, 958), "fadeIn": 1, "title": "Malèna", "artist": "HAUSER & Benedetta Caretta",
     "at": "IMG_7615", "name": "10-malena"},
    # El Nido's streets, markets and kids: La Califfa from the medley (the voice at 6:36).
    {"id": "xWIjxNdyiTI", "clip": (394, 544), "fadeIn": 1, "title": "La Califfa", "artist": "HAUSER & Benedetta Caretta",
     "at": "DSCF7571", "name": "11-la-califfa"},
    # Evening on the beach and Lio, the planes landing.
    {"id": "IIgtSr45eQs", "clip": (0, 62), "fadeIn": 1, "title": "Put Your Head on My Shoulder", "artist": "Carol Ann Whitley",
     "at": "DSCF7760", "name": "12-put-your-head-on-my-shoulder"},
    # Sabang: the road south, the resort and the rain.
    {"id": "MmzER7X2424", "clip": (0, 100), "fadeIn": 1, "title": "Prelude Op. 28 No. 15 \"Raindrop\"", "artist": "Chopin · Vladimir Horowitz",
     "at": "IMG_3560", "name": "13-raindrop"},
    # The boat to the Underground River, up to the first macaque (frame 301).
    {"id": "xWIjxNdyiTI", "clip": (1120, 1185), "fadeIn": 2, "title": "The Ecstasy of Gold", "artist": "HAUSER & Benedetta Caretta",
     "at": "IMG_3593", "name": "14-ecstasy-of-gold"},
    # The macaques, the jungle and the cave.
    {"id": "xWIjxNdyiTI", "clip": (28, 120), "fadeIn": 2, "title": "Gabriel's Oboe", "artist": "HAUSER & Benedetta Caretta",
     "at": "DSCF7947", "name": "15-gabriels-oboe"},
    # The village by the sea, the credits and goodbye.
    {"id": "xWIjxNdyiTI", "clip": (966, 1116), "fadeIn": 2, "title": "Cinema Paradiso", "artist": "HAUSER & Benedetta Caretta",
     "at": "DSCF8050", "name": "16-cinema-paradiso"},
]


def photo_duration(item: dict, *, titled: bool, in_run: bool) -> float:
    ratio = item["w"] / item["h"]
    hero = item["rating"] >= 4
    if in_run and not titled and not hero:
        return RUN_HOLD
    base = 5.5 if item["rating"] >= 5 else 4.5 if hero else 3.0 if item["rating"] >= 3 else 2.8
    if ratio >= 2.2:
        base = max(base, 6.0)  # panoramas need time to pan
    return max(base, 5.5) if titled else base


def seconds(date: str) -> float:
    return datetime.strptime(date[:19], "%Y:%m:%d %H:%M:%S").timestamp() if date else 0.0


TALKING: list[tuple[str, float, float]] = []
ROARING: list[tuple[str, float]] = []
NOISY_TALK: list[tuple[str, float, float]] = []


def main() -> None:
    items = timeline.load()
    order = [x for x in timeline.ordered(items) if x["stem"] not in OMIT]
    for stem, before in MOVE_BEFORE:
        moving = next(x for x in order if x["stem"] == stem)
        order.remove(moving)
        order.insert(next(i for i, x in enumerate(order) if x["stem"] == before), moving)
    opening = next(x for x in order if x["stem"] == OPENING)
    order.remove(opening)

    stems = {x["stem"] for x in order}
    named = (list(CHAPTERS) + list(CAPTIONS) + list(NAMES) + list(FLYERS) + list(QUICK_TOO) + list(RUN_JOIN)
             + [a for p in PORTRAIT_PAIRS for a in p])
    missing = [s for s in named if s not in stems]
    if missing:
        raise SystemExit(f"Editorial stems not in the sequence: {missing}")

    by_stem = {x["stem"]: x for x in order}
    for x in [opening] + order:
        if x["kind"] == "photo":
            x["w"], x["h"] = SIZES[x["stem"]]
        else:
            x["w"], x["h"] = x["ImageWidth"], x["ImageHeight"]
            if x["stem"] in ("PC000303", "PC000318"):  # portrait clips
                x["w"], x["h"] = min(x["w"], x["h"]), max(x["w"], x["h"])
        x["show_date"] = x["date"][:10].replace(":", "-") if x["date"] else ""

    def media(x: dict) -> dict:
        rating = max(x["rating"], 3) if x["stem"] in QUICK_TOO else x["rating"]
        entry = {"id": x["stem"], "rating": rating, "w": x["w"], "h": x["h"],
                 "thumb": f"assets/thumbs/{x['stem']}.jpg", "date": x["show_date"]}
        if x["stem"] in NAMES:
            entry["name"] = NAMES[x["stem"]]
        if x["kind"] == "photo":
            entry["src"] = f"assets/photos/{x['stem']}.jpg"
        else:
            entry["src"] = f"assets/video/{x['stem']}.mp4"
            entry["poster"] = f"assets/posters/{x['stem']}.jpg"
        return entry

    def video_slide(x: dict) -> dict:
        stem = x["stem"]
        length = float(x["Duration"])
        start, end = VIDEO_TRIM.get(stem, (0, 0))
        if stem not in VIDEO_TRIM:
            cap = VIDEO_CAP_RATED if x["rating"] >= 3 else VIDEO_CAP
            end = max(0.0, round(length - cap, 2))
            if end:
                VIDEO_TRIM[stem] = (0, end)
        slide = {**media(x), "kind": "video", "duration": round(length - start - end, 2),
                 "soundLeads": stem in VIDEO_SOUND_LEADS,
                 **({"musicLevel": VIDEO_MUSIC_LEVEL[stem]} if stem in VIDEO_MUSIC_LEVEL else {})}
        talk, noise = sound_profile(stem, start, slide["duration"])
        if stem in VIDEO_CLIP_VOLUME:
            slide["clipVolume"] = VIDEO_CLIP_VOLUME[stem]
        elif stem not in TALK_FORCE and (roar := roar_share(stem, start, slide["duration"])) >= ROAR_SHARE:
            # Mostly wind or wave roar: turned down to a trace; the music covers it at full volume.
            slide["clipVolume"] = ROAR_VOLUME
            ROARING.append((stem, roar))
        if stem in TALK_FORCE or (stem not in TALK_NEVER and talk >= TALK_SHARE and noise < NOISE_SHARE):
            slide["soundLeads"] = True
            slide.setdefault("musicLevel", TALK_MUSIC)
            TALKING.append((stem, talk, noise))
        elif talk >= TALK_SHARE:
            NOISY_TALK.append((stem, talk, noise))
        if stem in VIDEO_FULL_ONLY:
            slide["fullOnly"] = True
        if stem in SPOKEN:
            text, local, at = SPOKEN[stem]
            slide["spoken"] = {"text": text, "local": local, "at": at}
        return slide

    opening_slide = {**video_slide(opening), "opening": {"title": OPENING_TITLE[0], "subtitle": OPENING_TITLE[1]},
                     "chapter": 0, "caption": None, "fixed": True}
    slides: list[dict] = [
        opening_slide,
        {"id": "route-map", "kind": "map", "duration": 11, "rating": 5, "chapter": 0, "caption": None, "date": ""},
    ]
    chapters = [{"title": "The Route", "subtitle": "Five stops across the islands", "number": 0, "index": 0, "place": None}]
    pair_second = {b: a for a, b in PORTRAIT_PAIRS}
    pair_first = {a: b for a, b in PORTRAIT_PAIRS}
    pending_title = None
    chapter_no = 0
    last_photo = None  # (date, chapter) of the previous kept photo, for runs
    for x in order:
        stem = x["stem"]
        if stem in pair_second:
            continue  # shown with its partner
        if stem in CHAPTERS:
            chapter_no += 1
            title, subtitle, place = CHAPTERS[stem]
            chapters.append({"title": title, "subtitle": subtitle, "number": chapter_no,
                             "index": len(slides), "place": place})
            pending_title = TITLE_AT.get(stem, stem)
        slide: dict
        if stem in pair_first:
            partner = by_stem[pair_first[stem]]
            assert x["kind"] == partner["kind"] == "photo" and x["h"] > x["w"] and partner["h"] > partner["w"], stem
            slide = {"id": f"pair-{stem}", "kind": "pair", "items": [media(x), media(partner)],
                     "rating": max(media(x)["rating"], media(partner)["rating"]), "date": x["show_date"], "duration": 5.0}
        elif x["kind"] == "video":
            slide = video_slide(x)
        else:
            slide = {**media(x), "kind": "photo"}
            slide["motion"] = MOTION_OVERRIDE.get(stem, MOTION.get(stem))
        slide["chapter"] = chapter_no
        slide["caption"] = CAPTIONS.get(stem)
        if pending_title and (stem == pending_title or pair_first.get(stem) == pending_title):
            chap = chapters[-1]
            slide["stamp"] = {"title": chap["title"], "subtitle": chap["subtitle"], "number": chap["number"]}
            pending_title = None
        if slide["kind"] == "photo":
            gap = seconds(x["date"]) - last_photo[0] if last_photo and last_photo[1] == chapter_no else None
            no_run_place = chapters[-1].get("place") in NO_RUN_PLACES and stem not in RUN_KEEP
            in_run = (slide["rating"] < 4 and stem not in RUN_BREAK and stem not in NO_RUN and not no_run_place
                      and (stem in RUN_JOIN or (gap is not None and 0 <= gap <= RUN_GAP)))
            if in_run:
                slide["run"] = True
            slide["duration"] = photo_duration(x | {"rating": slide["rating"]}, titled="stamp" in slide, in_run=in_run)
            slide["duration"] = HOLD.get(stem, slide["duration"])  # an owner-set hold is exact
            if stem not in HOLD and not slide["caption"]:
                slide["duration"] = round(slide["duration"] + EXTRA.get(stem, 0), 2)
            if stem in FLYERS:
                slide["flyer"] = FLYERS[stem]
        elif slide["kind"] == "pair" and "stamp" in slide:
            slide["duration"] = 5.5
        if slide["kind"] in ("photo", "pair"):
            last_photo = (seconds(x["date"]), chapter_no)
        texts = [slide.get("caption")] + [i.get("name") for i in slide.get("items", [slide])]
        if slide["kind"] in ("photo", "pair") and any(texts) and stem not in HOLD:
            slide["duration"] = round(slide["duration"] + READ_TIME + EXTRA.get(stem, 0), 2)
        slides.append(slide)
    slides.append({"id": "credits", "kind": "credits", "duration": 12, "rating": 5, "chapter": chapter_no})
    slides.append({"id": "closing", "kind": "closing", "duration": 9, "rating": 5, "chapter": chapter_no})
    # Tropical side art: the first few vertical frames only; on every portrait it would turn kitsch.
    verticals = [x for x in slides if x["kind"] in ("photo", "video") and x["w"] / x["h"] < 1.45 and not x.get("opening")]
    for x in verticals[:SIDE_ART_VERTICALS]:
        x["sideArt"] = True

    music, cues = [], []
    for track, song in enumerate(MUSIC):
        start, end = song["clip"]
        music.append({"file": f"assets/music/{song['name']}.m4a", "title": song["title"], "artist": song["artist"],
                      "source": f"https://www.youtube.com/watch?v={song['id']}", "sourceId": song["id"],
                      "clip": [start, end], "startAt": 0, "maxPlay": end - start, "fadeIn": song.get("fadeIn", 0),
                      **({"cacheVersion": song["v"]} if song.get("v") else {})})
        index = next(i for i, slide in enumerate(slides)
                     if slide["id"] in (song["at"], f"pair-{song['at']}"))
        cues.append({"track": track, "index": index, "anchorId": slides[index]["id"], "fadeFrames": 2,
                     **({"fullOnly": True} if song.get("fullOnly") else {})})
    data = {"title": "Philippines · December 2025", "slides": slides, "chapters": chapters, "credits": CREDITS,
            "music": music, "musicCues": cues, "videoTrim": VIDEO_TRIM, "route": ROUTE,
            "tickers": [{"start": [sl["id"] for sl in slides].index(t["start"]), "end": [sl["id"] for sl in slides].index(t["end"]),
                         "label": t["label"], "lines": t["lines"]} for t in TICKERS]}
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    (WEB / "manifest.json").write_text(text, encoding="utf-8")
    (WEB / "manifest.js").write_text("window.PH_TRIP = " + text + ";\n", encoding="utf-8")

    photos = sum(1 for s in slides if s["kind"] == "photo") + 2 * sum(1 for s in slides if s["kind"] == "pair")
    videos = [s for s in slides if s["kind"] == "video"]
    total = sum(s["duration"] for s in slides)
    print(f"{len(slides)} slides · {photos} photos · {len(videos)} videos "
          f"({sum(s['duration'] for s in videos):.0f}s) · {len(chapters) - 1} chapters · {total / 60:.1f} min")
    print("talking (music at {:.0%}): ".format(TALK_MUSIC) + ", ".join(f"{a} {t:.0%}" for a, t, _ in TALKING))
    print("wind/wave roar turned down to 10%: " + ", ".join(f"{a} {r:.0%}" for a, r in ROARING))
    print("talking but windy/waves/rain (music covers): " + ", ".join(f"{a} {t:.0%}/{n:.0%}" for a, t, n in NOISY_TALK))


if __name__ == "__main__":
    main()
