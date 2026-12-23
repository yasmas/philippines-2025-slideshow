# Slideshow recipe — paste this into a future chat

Build a polished web slideshow from my photos and videos. First ask me the questions below, all in one round, and wait for my answers. Then make reasonable editorial decisions on your own, show me a short preview, and build the full show. Never modify my source files.

## Ask me first

1. **Source and occasion:** Which folder holds the photos and videos? Is it on removable media? If so, ingest it once into local masters in `Source/` (gitignored) and never rely on the drive again. What is the trip or event name, the places and route, and the tone? Do I want an opening card, a route map, chapter/place titles, captions, or a closing card? Any colors or visual motifs?
2. **Credits:** Who should be credited or thanked on a credits slide before the closing card (fellow travelers, guides, hosts, the tour company)? Which people should get name tags on their photos?
3. **Music:** Ask for links to the exact recordings. Ask which songs are **must-haves** and which are options. **Do not suggest tracks unless I ask.** When I do ask, list candidates with links, and download only the ones I pick. Once I send them, ask for the order, start timestamps, maximum play time, crossfades, and which video clips' own sound should win over the music. Check that my tracks cover the whole show, and ask for more if they don't. If the show will be public, remind me that the music must be OK to share.
4. **Pace:** Ask for the target running time. Remind me of the defaults in **Timing** below (2.8 s for 2★, 3.2 s for 3★, 4.5 s for 4★). Show an estimated runtime before building.
5. **Viewing and sharing:** Where will it play (Mac, iPad, iPhone, Android, TV), and how: a public web link (GitHub Pages), an offline copy, or both?

After the first build, as a separate step: give me a **video review table**, one row per clip with its duration and a link to the file. I mark each clip: drop, Full show only, both shows, trim (from start/end), or "its sound matters".

## Media manifest

- **Build a manifest first:** before making any editorial decisions, write one manifest entry for every photo and video. Each entry holds the file name, kind, capture time, dimensions, duration (videos), camera, GPS, **star rating**, and **keywords**. You can use a lower model sub-agent for that to save tokens.
- **Ratings:** read `Rating` with `exiftool` from the file, or from its `.xmp` sidecar if there is one (Lightroom/Photos ratings often live there). Accept only 1–5. A missing rating counts as **3**, so an unrated file is never dropped from the quick show by accident. Report how many files have no rating.
- **Keywords:** read `XMP:Subject`, `IPTC:Keywords`, and `HierarchicalSubject` (sidecar too), then merge and de-duplicate them. Use them as hints for places, chapters, people, and captions. Ask me what any special keywords mean (e.g. "skip", "hero", "title").
- **Camera clocks:** check every camera's clock against the phone (whose times and GPS are reliable) by comparing shots of the same moment. A camera left on another time zone needs a fixed offset (Nepal: the Fuji was on Hawaii time, +15:45). File counters wrap (DSCF9999 → DSCF0001), so define a shift by date or explicit ranges, never by "numbers above N".
- Keep the ratings and keywords on every slide in the generated show data, so the player can filter by them.

## Full show and quick show

- **The first screen has a control to choose Full show or Quick show.** Each option shows its slide count and estimated runtime. **Full is the default**; Quick is chosen on purpose. The choice can be changed while paused.
- **Quick show drops every photo and video rated below 3.** In a side-by-side portrait pair, drop only the low-rated half and show the other one alone. If a dropped slide carried a chapter/place title, move that title to the next kept slide so no chapter loses its title. I may promote individual low-rated photos or clips into Quick, or mark clips Full only.
- Music, preloading, and ducking must work the same in both modes. Show both runtimes in the proposal.
- **Slide numbers:** I review by slide number, and the two modes number differently. Whenever I give a number, check which photo it is in both modes and confirm against what I describe before editing. Reorders shift every later number.

## Editorial rules

- **Order:** chronological by original capture time (EXIF `DateTimeOriginal`), never file dates. Place videos by camera sequence number (after the previous photo from the same camera), then GPS and neighboring photos. Tell me where any uncertain clip landed. Small reorderings within a place are fine.
- **Curation:** trim repetitive shots and keep the best. Two related **portrait** photos may share the screen side by side - if you need to move pics around by 4-5 frames to collect 2 verticals, that's OK. Related landscape photos go full-size in quick succession, or in a brief, clean diagonal move. Never put three across.
- **Transitions:** quick, clean dissolves. Place changes can be slightly livelier, but short. No filmstrip borders, masks, broad light rays, or washes across the picture.
- **Titles:** small and horizontal; they drift gently and fade.
  - Chapter/place titles sit **bottom-left**. Captions sit **bottom-left** too, moving to **top-left** on a slide that also carries a chapter title.
  - A caption stays visible for the **whole slide**; it never fades on a shorter timer of its own.
  - Banners that move (e.g. a thank-you line) slide in and **stop mid-screen** so they can be read; nothing flies across the whole picture.
  - Name tags label people in a photo; a spoken word in a clip can get a timed title in English and the local script.
  - **Background facts** (a cave's length, its bats) go in a small **ticker at the bottom corner**: a label plus about 4 short lines, one every ~5 s, over a run of slides. It never covers the photos and is never a rolling-credits slide; that was too long.
- **Captions:** add them where they add real context: places, altitudes at high points, interesting local facts, and some humor or personal notes. If a fact can't be confirmed (e.g. which temple this is), say so and ask me; never present a guess as fact.
  - **Naming places by GPS:** compare the phone's GPS with the published coordinates of the candidate places, and the distances between stops (Philippines: Seven Commandos Beach vs the Big Lagoon). If it's still ambiguous, leave the caption off and ask me.
- **Videos:**
  - Trims are per clip, from the start and/or the end. Before cutting, look at a frame sheet so the cut lands on a clean moment (before people walk through the shot, before an off-hand remark).
  - **Default caps** until I review: 12 s for 2★ clips, 15 s for 3★. Check the frame sheet so a cap never chops the climax (Philippines: a plane landing lost its end), and list every capped clip in the video review table.
  - Decide the music under each clip per clip (see Audio below).
- **Never crop.** Every photo, video, and map shows all its edges (`object-fit: contain`). Tasteful side art may fill empty space but must never cover the media. Use it only on the map and the first 2–3 vertical photos; repeated on every portrait it looks kitsch.
- **Motion on every still:** move slowly toward faces in people photos, pan across panoramas, and zoom on everything else. Keep the whole image visible throughout. Motion pauses with the show and respects reduced-motion settings.
  - **Visible but slow:** about 3–10% zoom over a slide and pans of about ±1.5% (Philippines: `MOTION_STRENGTH = 1.75` on the Nepal motion plan). Nepal's original strength was too subtle to notice; double it was too fast.
  - **Action series** (several fast shots of one moment, like a basketball game) get **no motion** at all: they read like a flip-book.
- **Chapter bar:** any trip with **2 or more places** gets a **chapter navigation bar at the top** of the player: one button per chapter (plus the route map), the current chapter highlighted as the show plays, and a click jumps there (starting the right music). Only a single-place show goes without it. It hides in fullscreen with the other controls.
- **Album:** besides the show, build a thumbnail album: a chapter list beside a grid, a large-photo viewer, and "Play show from here".
- **Credits slide** before the closing card, with the people from question 2.

## Timing

- **Base:** **2.8 s for 2★, 3.2 s for 3★, 4.5 s for 4★**, 5.5 s for 5★ and for slides that open a chapter, 6 s or more for panoramas.
- **No guessed quick series:** never shorten photos because they look like a series (shot moments apart, same subject). Every photo gets its full base time **unless I name the slides to shorten** (then about **1.8 s** each, like a flip-book). Guessing by capture time was wrong too often in the Philippines show: different subjects, landscapes and sunsets got cut to 1.8 s and the show felt rushed.
- **4★ and 5★ photos always get their full time,** even inside a series I asked to shorten.
- **Exception in this show (Philippines):** the show is very long (~25 min), so it keeps **3.0 s for 3★**, and it still has the automatic quick series (1.8 s) it was built with, turned off for the El Nido sunset, Sabang (except the basketball flip-book), the Boracay landscapes and slides 80–90. Don't switch it to the defaults above.
- **If the show gets very long,** shrink these base times rather than dropping photos, and ask me first.
- **Reading time:** add **2 s** to a slide with a caption or name tag, **once**: no extra minimum for long captions on top of that (that made slides stay 7 s). A caption I say needs no extra time gets none. A video's caption adds no time.
- **Wow sequences** (a sunset) can get about **+1 s** on the photos I pick.
- **My overrides are exact:** when I set a slide's duration, use exactly that number, not "at least".
- **Opening card and route map:** about 5 s each.
- **After any timing change, rerun the music check.** If a song now runs out before the next one starts, let the previous song play a little longer (start the next song a slide or two later) rather than stretching a clip past its chosen ending.

## Media budget — hard rules

- **Never commit original photos or videos.** Originals and local masters stay in the project's `Source/` folder, which is gitignored. Git and the website contain only generated web versions.
- **Size for 4K, no larger:** photos fit inside 3840×2160 (portrait ones inside 2160×3840).
- **No over-sharpening:** resize each photo **once**, from the full-size master; never shrink at ingest and again for the web. No sharpening anywhere, and **never Lanczos**, which sharpens. iPhone photos are already sharpened by Apple: use bilinear for them, bicubic for camera photos. Thumbnails are made the same way. Before building everything, compare a few iPhone photos at 100% with the original.
- **Quality target:** no *visible* artifacts in a moving slideshow, where each photo shows for 3–4 s while panning or zooming. That's a SSIMULACRA2 score of about 75–80, not "visually lossless" (90+). Avoid blocking, sky banding, and smeared detail; finer differences won't be seen.
- **Formats:**
  - **SDR photos:** JPEG at quality 85 (progressive), ~1–2.5 MB at 4K depending on detail. It works everywhere and needs no fallback.
  - **HDR photos only:** 10-bit AVIF (BT.2020/PQ) at about quality 70, plus the SDR JPEG as fallback.
  - **Measured on Peru photos:** JPEG q85 ≈ score 81. WebP was no smaller than JPEG at the same score, so don't use it. AVIF q70 matched JPEG q85 at ~25% smaller. AVIF q50–60 smeared detail.
  - **Never commit near-maximum-quality exports** (Peru's Lightroom JPEGs were ~4.5 MB each) or HEIC copies.
  - **Videos:** H.264 + AAC MP4, 1080p, about 6–8 Mbit/s, with `moov` before `mdat` (faststart). Go above 1080p only for a clip that really needs it. iPhone HLG/HDR clips need tone-mapping to SDR (`avconvert` Preset1920x1080 worked when ffmpeg lacked zscale).
- **Budget:** the published site must stay **under 1 GB**. Getting close is fine if it keeps quality high. Estimate before building: about 1.8 MB per photo + 0.9 MB per video second + the music. The export script must fail above 1 GB. If it's over, lower the bitrate of the **longest videos first** and work down the list, then photo quality (down to JPEG q80 at most), or ask me what to cut. Never quietly drop media.
- **Check every conversion** visually: color, HDR exposure, orientation (portrait video stays portrait). A failed or wrong-looking AVIF must not be silently accepted.
- Before finishing, compare the source folder with the generated assets, so edited photos get regenerated and nothing new is missed.

## Music

- **Downloading from YouTube:** `yt-dlp -4 --js-runtimes node:$(which node) -f 140` (IPv4, the node JS runtime, and the native AAC stream). Python networking can stall on IPv6.
- **Choosing a section:** when I ask what else could fit, cut 2–3 short preview files of candidate sections and let me listen; don't just describe them.
- **No silence:** every music section (from one track's start to the next) must be at least **3 s shorter** than its track's clip, because each clip fades out over its last 2 s. Re-check this with a script (`tools/check_music.py`) in **both** Full and Quick after **every** timing change. Longer captions, added photos and moved tracks silently created gaps several times.
- **Only my songs.** Place my must-have songs first, then fill from the other options I sent. **Never add your own picks**, not even for a short gap: ask me for more songs instead.
- **Start where the fun begins:** skip intros, slow openings and applause. Find the spot by listening to the loudness and beat, and start in a gap just before a word. The file's own fade-in is only ~50 ms, so the first word is never swallowed; longer fades belong in the player.
- **Don't linger:** about 60–90 s per pop song, at most about 2–2.5 minutes for any piece; then switch.
- **A new song at every chapter.** Switch on a moment in the story (the first monkey, the end of the sunset), not purely on time.
- **No song plays twice.** Match the season and moment (e.g. a happy Christmas song for Christmas). Lyric-free music for wildlife and nature scenes. If a stretch feels melancholy or slow, I'll ask for something livelier.
- **Medleys:** one download can supply several tracks, each a clip of its own section.
- **Timing changes keep the switches on the same slides:** when photo durations change, extend or shorten each song's end instead of moving where it starts.
- **Tracks follow the slides:** each track starts at a slide, not a clock time. Jumping to a slide (stage list, album, arrows) starts the right track at the matching point.
- **Full-only tracks:** a track can play only in the Full show, to fill a gap that exists only there.

## Playback engineering

- **Preloading:** keep a small rolling window, the next ~3 images and the next video. Decode the next image before swapping, so there are no black gaps. Never preload the whole show; large images can exhaust an iPad's memory.
- **Memory:** remove old slide layers on a timer, not only on `requestAnimationFrame`. A hidden window gets no frames, and layers pile up.
- **Start from a Play tap.** Safari's autoplay rules decide everything about video and audio. These were learned the hard way on the Peru show:
  - Safari on **macOS and iOS** lets a media element play **with sound**, unattended, only if *that same element* was once played inside a user gesture. The permission belongs to the element and survives `src` changes.
    - So **don't create a new `<video>` per slide.** Create a pool of 2 video elements at startup and call `play()`/`pause()` on both inside the Play tap. Reuse them for every clip by swapping `src`: one plays while the other preloads the next clip.
    - The same goes for the music: unlock both crossfade `<audio>` elements in the Play tap.
  - Don't gate Safari workarounds on iOS detection. Mac Safari has the same rules. Chrome working proves nothing about Safari.
  - If play with sound is still rejected, **play muted** instead of showing the still image. The next tap (Play/resume) can restore sound. Never unmute from code without a gesture; Safari pauses the video.
  - `video.play()` can hang without settling. Add a **watchdog**: if `playing` doesn't fire within ~8 s, or a stall lasts ~10 s, show the still briefly and move on. The show must never freeze.
  - Guard the clip's `ended` handler so a manual jump doesn't also advance a slide.
  - iOS ignores `element.volume`, so a clip set to 10–30% would play at full volume there. On iOS, mute every clip whose sound doesn't lead (wind, waves, background) and keep sound only on clips where it matters (talking, live music).
  - The local preview server must support HTTP **Range** requests, or Safari video breaks. `python3 -m http.server` doesn't support them; use a small range-capable server script.
- **Audio:** keep the music audible while a clip buffers. **Classify every clip's sound automatically** (Apple's SoundAnalysis, `tools/classify_sound.m`: speech, laughter, wind, waves, water, singing) and set its mix from the result:

  | Clip sound | Clip volume | Music |
  |---|---|---|
  | People talking or laughing | 100% | 33% |
  | Wind, waves or water roar (half the clip or more) | 10–20% | 100%, covering it |
  | Talking drowned by wind or waves | low | 100% |
  | Live music in the clip (a band, singing) | 100% | 0, the song steps aside |
  | Plain background sound | 30% | 100% |

  - My overrides win: muting a clip that interrupts the music, or forcing a clip's sound (laughing, a motorbike).
  - The music dips and recovers over about half a second, never abruptly.
  - Report which clips landed in each group so I can check them.

  Seeking, skipping, pausing, fullscreen changes, returning to the start, and the end screen must never leave stray audio playing. Returning to the start cues the first track at its start time.
- **Mouse pointer:** while the show plays (and in fullscreen), hide it after 2 s without movement; any mouse move or key brings it back. Keep it visible while paused or in the album.
- **Fullscreen/presentation view** shows only the media and its titles: no player frame or controls.
  - Desktop and **Android**: the Fullscreen API hides the browser bars; nothing else is needed.
  - **iPhone** Safari cannot make a web page fullscreen. Ship a web app manifest (`display: fullscreen`) and icons, so "Add to Home Screen" opens the show without browser bars. Play starts presentation automatically when launched from the Home Screen. Show a one-time "Add to Home Screen" hint on iPhone/iPad only.
- **Cache-busting:** bump `?v=` on every changed CSS/JS file **and the show data**. Changed videos and music need a new `?v=` or a new file name too, or iPads keep the old one.

## Testing

- **Test in Safari, not just Chrome.** Ask me to enable Safari → Settings → Advanced → "Show features for web developers", then Develop → **Allow Remote Automation**. Then drive it with `safaridriver`.
  - Click Play with a real WebDriver click (a real gesture). The first click is often swallowed: click once, then wait up to ~5 s before trying again, or retries will toggle playback.
  - Advance slides with script clicks (not gestures, like the show's own timer).
  - Check that every video slide plays: `currentTime` advancing and the poster image hidden.
  - Don't run a long Safari test while I'm using Safari.
  - If `safaridriver` says Safari is "already paired with another WebDriver session", ask me to close the automation window; don't keep retrying.
- Automated Chrome in a hidden or background window will not play video, so that's not a valid test. Headless Chrome screenshots need a fresh `--user-data-dir` per shot.
- Test **both** Full and Quick modes, including switching modes while paused.
- Check every frame for blank media, black flashes, wrong colors, clipped edges, and stale titles. Test chapter changes, every video, every music handoff, the last slide, and repeated play/seek/return-to-start.
- The iPad/iPhone must be tested on the device itself; a desktop pass proves nothing about iPad audio.

## Publishing (GitHub Pages)

- **One repo.** Set up git right after the first build. The project folder is the git repo, linked to GitHub, named `<country>-<year>-slideshow` (e.g. `philippines-2025-slideshow`). `.github/workflows/pages.yml` exports only the referenced files from `Web/` and deploys them on every push. Pages source: "GitHub Actions". `Source/` is in `.gitignore`.
- **Public or private:** Pages from a **private** repo needs GitHub Pro; on GitHub Free the repo must be public, so everything committed is public. Either way the **site** is public to anyone with the link. Before the first push, review the media and metadata (GPS especially).
- **Size limits:** files over 50 MB trigger a warning, and over 100 MB are rejected.
- **Big first push:** on a slow upload, split it into commits of ≤ 300 MB and push them one at a time; a single ~1 GB push can get dropped. Check the push's exit code; don't pipe it through `tail`.
- **Edits after the site is live:** don't publish automatically after every change. When I'm sending a stream of edits, apply them locally (I review on the local server), hold the commit/push, and suggest publishing once I stop asking for changes. **Remind me about unpublished changes before I end the session.** After a publish, check the live site once, with a single watcher for the newest push.
- Verify the **deployed** site, not just the local copy.

## Adding photos later

- Re-scan the source folders, list what's new, ingest only that, and place it by capture time and GPS. Show me where each file landed.
- **A second phone** is fine: its photos carry their own times and GPS. Its videos follow its own photo numbering.
- **WhatsApp files** have no capture time and odd names: give them short safe names, place them by what they show (outfits, place), and ask for the originals, since WhatsApp copies are low resolution.
- **An edited copy** (e.g. `IMG_7800-2`) replaces the original in the show; it is not added beside it. Say so.

## Deliverables

1. **A short proposal:** story order, sample layouts and motion, music placement, projected runtime, projected site size (against the 1 GB budget), and only the questions that truly need my choice.
2. **A working preview,** then the full show.
3. **A validation summary:** frame count, runtime, music coverage (no gaps in either mode), site size against the budget, what was tested (Safari included), and the live link.

## Reference implementation

`~/Camera/Slideshows/2026-01-01 Philipines/Web/` (live at https://yasmas.github.io/philippines-2025-slideshow/) is the newest working example, **not a generic template**. It adds the sound classifier, the music coverage check, the fact ticker and single-pass resampling to the Nepal code (`~/Camera/Slideshows/2024-03-28 Nepal/Web/`):

- **Reuse:** `index.html`, `app.js` (video pool, watchdog, music cues anchored to slides with per-clip music levels, rolling preload, album, Home Screen app support), `playback_plan.js` (Full/Quick derivation), `style.css`, `site.webmanifest`, and `tools/` (source ingest, timeline, manifest builder, media and music prep, motion plan, range-capable `serve.py`, Pages exporter, Safari checks).
- **Remove first:** the trip-specific names, captions, timings, music, overrides and editorial choices in `tools/build_manifest.py`.
