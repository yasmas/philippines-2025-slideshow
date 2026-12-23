(() => {
  'use strict';
  const trip = window.PH_TRIP;
  const PLAN = window.PH_PLAYBACK_PLAN;
  if (!trip || !trip.slides?.length || !PLAN) return;
  // The full show is the default; QUICK is chosen on the start screen (or ?mode=quick).
  const fullPlan = PLAN(trip, 'full');
  const quickPlan = PLAN(trip, 'quick');
  let playlist = fullPlan;
  const $ = id => document.getElementById(id);
  const stage = $('stage');
  const theater = $('theater');
  const shell = document.querySelector('.app-shell');
  let audio = $('musicAudio');
  let standbyAudio = $('nextMusicAudio');
  const hasMusic = trip.music.length > 0;
  const ui = {
    prev: $('prevBtn'), next: $('nextBtn'), play: $('playBtn'), playIcon: $('playIcon'),
    progress: $('progress'), fill: $('progressFill'), marker: $('progressMarker'), current: $('frameCurrent'), total: $('frameTotal'),
    chapter: $('chapterName'), kicker: $('chapterKicker'), date: $('frameDate'),
    nav: $('chapterNav'),
    music: $('musicBtn'), musicState: $('musicState'), fullscreen: $('fullscreenBtn'), credit: $('trackCredit'), loading: $('loadingNote'),
    chooser: $('modeChooser'), quick: $('quickMode'), full: $('fullMode'), quickSummary: $('quickSummary'), fullSummary: $('fullSummary'),
    mode: $('modeBtn'), albumBtn: $('albumBtn')
  };
  const state = { index: 0, pendingIndex: null, pendingLayer: null, transitionId: 0, playing: false, begun: false, timer: null,
    slideStarted: 0, remaining: 0, video: null, layer: null, track: 0, muted: false, ducked: false, duckLevel: 0, raf: null,
    trackReady: false, finalLoop: false, incoming: null, ended: false };
  const imagePreloads = new Map();
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const isIOS = /iPad|iPhone|iPod/.test(navigator.userAgent) ||
    (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);

  // ---------- Art ----------
  const SVG_NS = 'http://www.w3.org/2000/svg';
  const PLANE = `<path d="M0-13c1.6 0 2.4 1.6 2.4 3.2V-4l10 6v2.6l-10-3.2v6l3.2 2.6V12L0 10.6-5.6 12v-1.9l3.2-2.6v-6l-10 3.2V2l10-6v-5.8C-2.4-11.4-1.6-13 0-13z"/>`;
  const PALM = `<svg class="palm-art" viewBox="0 0 160 300" aria-hidden="true"><g fill="none" stroke-linecap="round">
    <path d="M86 296C80 230 74 170 80 96" stroke="#7a5532" stroke-width="9"/>
    <path d="M86 296C80 230 74 170 80 96" stroke="#a87a4b" stroke-width="3" stroke-dasharray="2 9"/></g>
    <g fill="#1f6f63"><path d="M80 96C56 70 26 72 4 92c26-8 50-6 76 4z"/><path d="M80 96C70 60 44 42 14 44c26 10 46 26 66 52z"/>
    <path d="M80 96c4-36 26-60 56-66-18 18-34 40-56 66z"/><path d="M80 96c26-22 56-24 78-6-28-4-52-2-78 6z"/>
    <path d="M80 96c18 10 32 30 36 58-14-20-24-36-36-58z"/><path d="M80 96c-18 10-34 28-42 54 14-18 26-34 42-54z"/></g>
    <g fill="#c98b3a"><circle cx="76" cy="102" r="6"/><circle cx="86" cy="104" r="6"/><circle cx="81" cy="111" r="5.5"/></g></svg>`;
  const HIBISCUS = `<svg viewBox="-20 -20 40 40" aria-hidden="true"><g fill="#ef6a4c">${[0, 72, 144, 216, 288].map(a =>
    `<ellipse cx="0" cy="-9" rx="7" ry="10" transform="rotate(${a})"/>`).join('')}</g><circle r="3.4" fill="#f6c453"/></svg>`;

  function sideArt(slide, ratio) {
    const art = document.createElement('div');
    art.className = 'side-art'; art.setAttribute('aria-hidden', 'true');
    art.style.setProperty('--ar', ratio.toFixed(4));
    art.innerHTML = `<div class="band left">${PALM}</div><div class="band right">${PALM}</div>`;
    art.querySelector('.band.right svg').style.transform = 'scaleX(-1)';
    return art;
  }

  function cardScene(kind) {
    const scene = document.createElement('div');
    scene.className = `card-scene ${kind}`;
    const palms = `<div class="palm left">${PALM}</div><div class="palm right">${PALM}</div>`;
    if (kind === 'credits') {
      const songs = trip.music.filter((song, i, all) => all.findIndex(other => other.title === song.title) === i);
      const sections = [...(trip.credits || []), ...(songs.length ? [['Music', songs.map(song => `${song.title} — ${song.artist}`)]] : [])];
      scene.innerHTML = `${palms}<div class="pass"><div class="pass-main">
        <div class="pass-top"><span class="airline"><svg viewBox="-14 -14 28 28">${PLANE}</svg> ISLAND AIR</span><span>BOARDING PASS</span></div>
        <div class="pass-route"><b>MNL</b><span class="dash"></span><svg viewBox="-14 -14 28 28" class="mini-plane">${PLANE}</svg><span class="dash"></span><b>PPS</b></div>
        <div class="pass-body"></div></div>
        <div class="pass-stub"><span>GATE</span><b>25</b><span>SEAT</span><b>DEC</b><span>CLASS</span><b>FIRST</b><div class="barcode"></div></div></div>`;
      const body = scene.querySelector('.pass-body');
      for (const [heading, names] of sections) {
        const section = document.createElement('section');
        section.className = heading === 'Music' ? 'music' : '';
        const h = document.createElement('h3'); h.textContent = heading;
        section.append(h);
        for (const name of names) {
          const p = document.createElement('p');
          const plain = typeof name === 'string';
          p.textContent = plain ? name : name.text;
          if (!plain && name.small) p.className = 'small';
          section.append(p);
        }
        body.append(section);
      }
    } else {
      const route = trip.chapters.slice(1).map(c => c.title.toUpperCase()).join('  ✦  ');
      scene.innerHTML = `${palms}<div class="poster"><div class="poster-inner">
        <span class="kicker">PHILIPPINES · DECEMBER 2025</span>
        <h1>Maraming salamat</h1><h2>Thank you, Philippines — until the next island</h2>
        <p class="route">${route}</p><div class="flower">${HIBISCUS}</div>
        <button class="again" type="button">PLAY AGAIN ↺</button></div></div>`;
      scene.querySelector('.again').addEventListener('click', event => {
        event.stopPropagation(); returnToStart(); play();
      });
    }
    return scene;
  }

  // The route map: the islands drawn from Natural Earth outlines; places light
  // up in travel order while a plane flies each flight leg and a dashed line
  // draws each road leg. SMIL animations, paused and resumed with the show.
  function routeScene(slide) {
    const map = trip.route;
    const scene = document.createElement('div'); scene.className = 'map-scene';
    const svg = document.createElementNS(SVG_NS, 'svg');
    svg.setAttribute('viewBox', `0 0 ${map.width} ${map.height}`);
    svg.setAttribute('preserveAspectRatio', 'xMidYMid meet');
    svg.setAttribute('class', 'route-map');
    svg.setAttribute('role', 'img'); svg.setAttribute('aria-label', 'Route map: Manila, Boracay, San Luis, El Nido and Sabang');
    const at = key => map.places[key].xy;
    const visits = ['manila', ...map.legs.map(leg => leg.to)].filter((key, i, all) => all.indexOf(key) === i);
    const legStart = 1.0, legGap = 1.75;
    const popTime = { manila: 0.4 };
    let paths = '', movers = '', masks = '';
    map.legs.forEach((leg, i) => {
      const [x1, y1] = at(leg.from), [x2, y2] = at(leg.to);
      const mx = (x1 + x2) / 2, my = (y1 + y2) / 2, dx = x2 - x1, dy = y2 - y1, len = Math.hypot(dx, dy);
      const bend = leg.mode === 'plane' ? 0.28 : 0.08;
      const cx = mx - dy / len * len * bend, cy = my + dx / len * len * bend;
      const d = `M${x1},${y1} Q${cx.toFixed(1)},${cy.toFixed(1)} ${x2},${y2}`;
      const begin = (legStart + i * legGap).toFixed(2), dur = leg.mode === 'plane' ? 1.5 : 1.1;
      // Each leg's dashed line is revealed by a mask that draws along it.
      masks += `<mask id="leg-mask-${i}" maskUnits="userSpaceOnUse" x="0" y="0" width="${map.width}" height="${map.height}">
        <path d="${d}" fill="none" stroke="#fff" stroke-width="24" pathLength="100" stroke-dasharray="100 100" stroke-dashoffset="100">
        <animate attributeName="stroke-dashoffset" from="100" to="0" begin="${begin}s" dur="${dur}s" fill="freeze"/></path></mask>`;
      paths += `<path class="leg ${leg.mode}" d="${d}" mask="url(#leg-mask-${i})"/>`;
      if (leg.mode === 'plane') {
        movers += `<g class="jet" opacity="0"><g transform="rotate(90) scale(1.7)">${PLANE}</g>
          <animateMotion path="${d}" begin="${begin}s" dur="${dur}s" rotate="auto" fill="freeze" calcMode="spline" keyTimes="0;1" keySplines=".4 0 .4 1"/>
          <animate attributeName="opacity" values="0;1;1;0" keyTimes="0;.12;.85;1" begin="${begin}s" dur="${dur}s" fill="freeze"/></g>`;
      }
      if (!(leg.to in popTime)) popTime[leg.to] = Number(begin) + dur;
    });
    let places = '';
    visits.forEach((key, i) => {
      const [x, y] = at(key), place = map.places[key];
      const begin = popTime[key].toFixed(2);
      const left = key === 'elnido' || key === 'sabang';
      places += `<g class="place" opacity="0" transform="translate(${x} ${y})">
        <circle class="halo" r="22"/><circle class="dot" r="11"/><text class="num" y="5">${i + 1}</text>
        <text class="name" x="${left ? -24 : 24}" y="9" text-anchor="${left ? 'end' : 'start'}">${place.name}</text>
        <animate attributeName="opacity" from="0" to="1" begin="${begin}s" dur="0.45s" fill="freeze"/></g>`;
    });
    svg.innerHTML = `<defs><radialGradient id="sea" gradientUnits="userSpaceOnUse" cx="${map.width * 0.62}" cy="${map.height * 0.45}" r="${map.width * 0.8}"><stop offset="0" stop-color="#1c7d84"/><stop offset="1" stop-color="#0a3b4a"/></radialGradient>${masks}</defs>
      <rect x="-3000" y="-3000" width="${map.width + 6000}" height="${map.height + 6000}" fill="url(#sea)"/>
      <path class="land" d="${map.land}"/>${paths}${places}${movers}`;
    const legend = document.createElement('div'); legend.className = 'map-legend';
    legend.innerHTML = `<span class="kicker">THE ROUTE · DECEMBER 2025</span><h2>Five stops, three islands</h2>
      <ol>${trip.chapters.slice(1).map(c => `<li><b>${c.number}</b>${c.title}</li>`).join('')}</ol>
      <p><svg viewBox="-14 -14 28 28">${PLANE}</svg> flights <i class="road"></i> by road</p>`;
    scene.append(svg, legend);
    scene._svg = svg;
    return scene;
  }

  // ---------- Video pool ----------
  // Safari (macOS and iOS) only lets a video play with sound, unattended, if
  // that same element was once played inside a user gesture. Two elements are
  // unlocked by the Play tap and then reused for every clip: one plays while
  // the other preloads the next clip or holds the outgoing frame.
  const videoPool = [0, 1].map(() => {
    const video = document.createElement('video');
    video.preload = 'auto'; video.playsInline = true;
    video.setAttribute('playsinline', ''); video.setAttribute('webkit-playsinline', '');
    return video;
  });
  // iOS ignores element volume: under music, only clips whose sound leads keep it.
  const clipHasSound = slide => !state.muted && slide.clipVolume !== 0 && (!hasMusic || !isIOS || slide.soundLeads);
  const clipVolume = slide => slide.clipVolume ?? (!hasMusic || slide.soundLeads ? 1 : 0.3);
  function unlockVideoPool() {
    for (const video of videoPool) {
      if (video === state.video) continue;
      video.play().catch(() => {});
      video.pause();
    }
  }
  function loadVideo(video, slide) {
    if (video._source === slide.src) return;
    video._source = slide.src; video.src = slide.src; video.load();
  }
  function acquireVideo(slide) {
    const free = videoPool.filter(video => video !== state.video);
    const video = free.find(item => item._source === slide.src && !item._layer) ||
      free.find(item => !item._layer) || free[0];
    if (video._layer) discardLayer(video._layer);
    video._listeners?.abort(); video._listeners = new AbortController();
    clearVideoWatchdog(video);
    loadVideo(video, slide);
    video.poster = slide.poster;
    video.muted = !clipHasSound(slide); video.volume = clipVolume(slide);
    video.setAttribute('aria-label', `Trip video, ${chapterOf(slide).title}`);
    return video;
  }
  function releaseVideo(video) {
    clearVideoWatchdog(video);
    video._listeners?.abort(); video._listeners = null;
    video._layer = null; video._source = null; video._starting = false;
    video.pause(); video.removeAttribute('src'); video.removeAttribute('poster'); video.load();
    video.remove();
  }
  function clearVideoWatchdog(video) { clearTimeout(video._watchdog); video._watchdog = null; }
  function watchVideo(video, milliseconds) {
    // Never leave the show frozen on a still frame if a clip will not start.
    clearVideoWatchdog(video);
    video._watchdog = setTimeout(() => {
      video._watchdog = null;
      if (state.video !== video || !state.playing) return;
      video._starting = false;
      console.warn('Video did not start in time; continuing:', video._source);
      state.ducked = false; adjustMusic();
      ui.loading.textContent = 'This clip could not play; continuing shortly';
      ui.loading.hidden = false;
      schedule(2500);
    }, milliseconds);
  }

  // ---------- Labels ----------
  const MONTHS = { '12': 'DEC', '01': 'JAN' };
  function formatDate(value) {
    if (!value) return 'DECEMBER 2025';
    const [year, month, day] = value.slice(0, 10).split('-');
    return `${Number(day)} ${MONTHS[month] || month} ${year}`;
  }
  function durationLabel(seconds) { return `${Math.floor(seconds / 60)}:${String(Math.round(seconds % 60)).padStart(2, '0')}`; }
  function chapterOf(slide) { return trip.chapters[slide.chapter] || trip.chapters[0]; }
  const two = n => String(n).padStart(2, '0');
  ui.quickSummary.textContent = `${quickPlan.slides.length} frames · about ${durationLabel(quickPlan.duration)}`;
  ui.fullSummary.textContent = `${fullPlan.slides.length} frames · about ${durationLabel(fullPlan.duration)}`;
  function updateModeUi() {
    ui.total.textContent = String(playlist.slides.length).padStart(3, '0');
    ui.mode.textContent = playlist.mode.toUpperCase();
    ui.mode.setAttribute('aria-label', `Switch to ${playlist.mode === 'quick' ? 'full' : 'quick'} slideshow`);
    ui.quick.setAttribute('aria-pressed', String(playlist.mode === 'quick'));
    ui.full.setAttribute('aria-pressed', String(playlist.mode === 'full'));
  }
  updateModeUi();
  if (!hasMusic) ui.credit.textContent = 'PHILIPPINES · DECEMBER 2025';

  // ---------- Building a slide ----------
  function photoImage(src, alt) {
    const img = document.createElement('img');
    img.src = src; img.alt = alt; img.decoding = 'async'; img.draggable = false;
    return img;
  }
  function applyPhotoMotion(img, slide, frame) {
    const cue = slide.motion || { mode: 'zoom-in', scale: 1.025 };
    if (reducedMotion || cue.mode === 'hold') return null;
    img.classList.add('photo-motion', `motion-${cue.mode}`);
    if (cue.mode === 'pan') img.classList.add(`pan-${cue.direction}`);
    img.style.setProperty('--motion-duration', `${slide.duration}s`);
    // The plan's gentle amounts, made clearly visible on short holds.
    const MOTION_STRENGTH = 1.75;
    const scale = 1 + ((cue.scale || 1.025) - 1) * MOTION_STRENGTH;
    img.style.setProperty('--motion-min-scale', String(1 / scale));
    if (!cue.focus) return null;
    // Map a face in source-image coordinates into the letterboxed display box.
    const updateFocus = () => {
      const width = frame.clientWidth, height = frame.clientHeight;
      if (!img.naturalWidth || !width || !height) return;
      const fit = Math.min(width / img.naturalWidth, height / img.naturalHeight);
      const shownWidth = img.naturalWidth * fit, shownHeight = img.naturalHeight * fit;
      img.style.setProperty('--focus-x', `${((width - shownWidth) / 2 + cue.focus[0] * shownWidth) / width * 100}%`);
      img.style.setProperty('--focus-y', `${((height - shownHeight) / 2 + cue.focus[1] * shownHeight) / height * 100}%`);
    };
    img.addEventListener('load', updateFocus);
    const observer = new ResizeObserver(updateFocus);
    observer.observe(frame);
    if (img.complete) requestAnimationFrame(updateFocus);
    return () => { observer.disconnect(); img.removeEventListener('load', updateFocus); };
  }
  function overlays(layer, slide) {
    if (slide.stamp) {
      // A luggage tag: chapter number, place, a line about it.
      const s = slide.stamp;
      const stamp = document.createElement('div'); stamp.className = 'stamp';
      stamp.style.setProperty('--stamp-time', `${Math.min(slide.duration, 7)}s`);
      stamp.innerHTML = `<span class="tag-num"><i>STOP</i>${two(s.number)}</span><span class="words"><h1></h1><p></p></span>`;
      stamp.querySelector('h1').textContent = s.title;
      stamp.querySelector('p').textContent = s.subtitle;
      layer.append(stamp);
    }
    if (slide.flyer) {
      // A message gliding across the picture, after the stage stamp settles.
      const flyer = document.createElement('div'); flyer.className = 'flyer';
      flyer.textContent = slide.flyer;
      layer.append(flyer);
    }
    if (slide.caption) {
      const caption = document.createElement('div'); caption.className = 'caption';
      caption.textContent = slide.caption;
      caption.style.setProperty('--caption-time', `${slide.duration}s`);
      if (slide.stamp) caption.style.animationDelay = '1.2s';
      layer.append(caption);
    }
  }
  // A person's name, inside the bottom of their own photo. For a single photo
  // the tag is placed within the fitted image box, never over the letterbox.
  function nameTag(name, slide, ratio) {
    const tag = document.createElement('span'); tag.className = 'name-tag';
    tag.textContent = name;
    tag.style.setProperty('--caption-time', `${slide.duration}s`);
    if (ratio) tag.style.setProperty('--fit-h', `min(100cqh, ${(100 / ratio).toFixed(3)}cqw)`);
    return tag;
  }
  // Facts ticker: short lines roll up one by one in the bottom-right corner,
  // starting when the show reaches the ticker's first slide. Jumping out of
  // its range hides it; pausing the show pauses it.
  const ticker = document.createElement('div');
  ticker.className = 'ticker'; ticker.hidden = true; ticker.setAttribute('aria-live', 'polite');
  stage.append(ticker);
  let tickerOn = null;
  function syncTicker(slide) {
    const t = (trip.tickers || []).find(x => slide.originalIndex >= x.start && slide.originalIndex <= x.end);
    if (!t) { ticker.hidden = true; tickerOn = null; return; }
    if (tickerOn === t) return;
    const first = playlist.slides.find(s => s.originalIndex >= t.start);
    if (slide !== first) return; // jumped into the middle: stay quiet
    tickerOn = t;
    ticker.innerHTML = '<span class="ticker-label"></span><div class="ticker-lines"></div>';
    ticker.querySelector('.ticker-label').textContent = t.label;
    const box = ticker.querySelector('.ticker-lines');
    t.lines.forEach((line, i) => {
      const el = document.createElement('p'); el.textContent = line;
      el.style.animationDelay = `${i * 5}s`;
      box.append(el);
    });
    ticker.style.setProperty('--ticker-time', `${t.lines.length * 5}s`);
    ticker.hidden = false;
  }

  function makeLayer(slide) {
    const layer = document.createElement('div');
    layer.className = `slide-layer kind-${slide.kind}`;
    if (slide.kind === 'closing' || slide.kind === 'credits') {
      layer.append(cardScene(slide.kind));
      return layer;
    }
    if (slide.kind === 'map') {
      const scene = routeScene(slide);
      layer.append(scene); layer._map = scene._svg;
      return layer;
    }
    const frame = document.createElement('div'); frame.className = 'media-frame';
    let ratio = (slide.w || 16) / (slide.h || 9);
    if (slide.kind === 'video') {
      const video = acquireVideo(slide);
      const poster = photoImage(slide.poster, 'Still frame from the video');
      poster.className = 'video-poster';
      const listen = (type, handler) => video.addEventListener(type, handler, { signal: video._listeners.signal });
      listen('playing', () => {
        poster.hidden = true;
        if (state.video === video && state.playing) {
          clearVideoWatchdog(video);
          ui.loading.hidden = true;
          state.ducked = !video.muted && slide.soundLeads; state.duckLevel = slide.musicLevel ?? 0;
          adjustMusic();
          schedule(Math.max(500, (slide.duration - video.currentTime) * 1000 + 250));
        }
      });
      listen('waiting', () => {
        if (state.video === video && state.playing) {
          clearTimer(); state.ducked = false; adjustMusic(); watchVideo(video, 10000);
        }
      });
      // The clip's end and its timer can both fire; advance only once.
      listen('ended', () => { if (state.playing && state.video === video && state.pendingIndex === null) next(); });
      listen('error', () => {
        poster.hidden = false; releaseVideo(video); layer._video = null;
        if (state.video !== video) return;
        clearTimer(); state.video = null; state.ducked = false; adjustMusic();
        if (state.playing) {
          ui.loading.textContent = 'This clip could not load; continuing shortly';
          ui.loading.hidden = false; schedule(2500);
        }
      });
      frame.append(video, poster); layer._video = video; video._layer = layer;
      if (slide.spoken) {
        // A word said in the clip appears exactly when it is said.
        const spoken = document.createElement('div'); spoken.className = 'spoken';
        spoken.innerHTML = '<span class="en"></span><span class="local"></span>';
        spoken.querySelector('.en').textContent = slide.spoken.text;
        spoken.querySelector('.local').textContent = slide.spoken.local;
        layer.append(spoken);
        const sync = () => spoken.classList.toggle('show', video.currentTime >= slide.spoken.at);
        listen('timeupdate', sync); listen('seeked', sync);
      }
      if (slide.opening) {
        // The landing clip opens the show; the welcome sits beneath it.
        const title = document.createElement('div'); title.className = 'welcome';
        title.innerHTML = '<span class="rule"></span><h1></h1><p></p>';
        title.querySelector('h1').textContent = slide.opening.title;
        title.querySelector('p').textContent = slide.opening.subtitle;
        layer.append(title);
      }
    } else if (slide.kind === 'pair') {
      frame.classList.add('pair');
      ratio = slide.items.reduce((sum, item) => sum + item.w / item.h, 0) * 1.03;
      for (const item of slide.items) {
        const cell = document.createElement('div'); cell.className = 'cell';
        cell.style.setProperty('--cell-ar', `${item.w} / ${item.h}`);
        cell.append(photoImage(item.src, item.name || `Philippines trip photograph, ${chapterOf(slide).title}`));
        if (item.name) cell.append(nameTag(item.name, slide));
        frame.append(cell);
      }
    } else {
      const img = photoImage(slide.src, `Philippines trip photograph, ${chapterOf(slide).title}`);
      frame.append(img);
      if (slide.kind === 'photo') layer._cleanup = applyPhotoMotion(img, slide, frame);
      if (slide.name) frame.append(nameTag(slide.name, slide, slide.w / slide.h));
    }
    // The manifest marks the few frames that get carved-window side art.
    if (slide.sideArt && ratio < 1.45) layer.append(sideArt(slide, ratio));
    layer.append(frame);
    overlays(layer, slide);
    return layer;
  }

  // ---------- Timing and progress ----------
  function clearTimer() { if (state.timer) clearTimeout(state.timer); state.timer = null; }
  function schedule(milliseconds) {
    clearTimer(); state.remaining = milliseconds; state.slideStarted = performance.now();
    state.timer = setTimeout(next, milliseconds);
  }
  function updateProgress() {
    let fraction = 0;
    if (state.playing) {
      if (state.video && state.video.duration && Number.isFinite(state.video.duration)) {
        fraction = Math.min(1, state.video.currentTime / state.video.duration);
      } else if (state.remaining) fraction = Math.min(1, (performance.now() - state.slideStarted) / state.remaining);
    }
    const position = ((state.index + fraction) / playlist.slides.length) * 100;
    ui.fill.style.width = `${position}%`; ui.marker.style.left = `${position}%`;
    updateMusic();
    if (state.playing) state.raf = requestAnimationFrame(updateProgress);
  }

  // ---------- Music (ready for tracks added to the manifest later) ----------
  const clamp = (value, low = 0, high = 1) => Math.min(high, Math.max(low, value));
  function songUrl(track) {
    const song = trip.music[track];
    return song.file + (song.cacheVersion ? `?v=${encodeURIComponent(song.cacheVersion)}` : '');
  }
  function showTrackCredit(track) {
    const song = trip.music[track];
    ui.credit.textContent = `NOW PLAYING · ${song.title.toUpperCase()} · ${song.artist.toUpperCase()}`;
  }
  function cancelIncoming() {
    state.incoming = null;
    standbyAudio.pause(); standbyAudio.removeAttribute('src'); standbyAudio.load();
  }
  // offset: seconds into the track's clip, so a jump lands where the music
  // would be had the show played through to this frame.
  function setTrack(number, playNow = true, offset = 0) {
    if (!hasMusic) return;
    cancelIncoming();
    state.track = number; state.trackReady = false; state.finalLoop = false; state.trackOffset = offset;
    audio.src = songUrl(number); showTrackCredit(number); audio.load();
    if (playNow && state.playing && audio.readyState >= 1) startTrack();
    adjustMusic();
  }
  function startTrack() {
    if (!hasMusic) return;
    const song = trip.music[state.track];
    if (!state.trackReady || audio.currentTime < (song.startAt || 0) - 0.1) {
      const offset = state.trackReady ? 0 : state.trackOffset || 0;
      audio.currentTime = (song.startAt || 0) + offset; state.trackReady = true;
      // Landing mid-song: a short fade-in instead of an abrupt start.
      state.resyncAt = offset > 0 ? performance.now() : 0;
    }
    if (song.maxPlay && audio.currentTime - (song.startAt || 0) >= song.maxPlay) return;
    if (state.playing) audio.play().catch(error => { console.warn('Music playback failed:', error.name, error.message); ui.musicState.textContent = 'TAP'; });
  }
  function slideElapsed() {
    const slide = playlist.slides[state.index];
    if (!slide) return 0;
    if (state.video && Number.isFinite(state.video.currentTime)) return clamp(state.video.currentTime, 0, slide.duration);
    if (!state.remaining) return 0;
    const elapsed = slide.duration - state.remaining / 1000 + (state.playing ? (performance.now() - state.slideStarted) / 1000 : 0);
    return clamp(elapsed, 0, slide.duration);
  }
  function timeToCue(cue) {
    let seconds = -slideElapsed();
    for (let index = state.index; index < cue.index; index++) seconds += playlist.slides[index].duration;
    return Math.max(0, seconds);
  }
  function nextMusicCue() { return playlist.musicCues.find(cue => cue.track > state.track && cue.index > state.index); }
  function prepareIncoming(cue) {
    if (state.incoming?.cue.track === cue.track) return;
    cancelIncoming();
    state.incoming = { cue, started: false, starting: false };
    standbyAudio.volume = 0; standbyAudio.muted = state.muted;
    standbyAudio.src = songUrl(cue.track); standbyAudio.load();
  }
  function startIncoming() {
    const incoming = state.incoming;
    if (!incoming || incoming.started || incoming.starting || !state.playing || standbyAudio.readyState < 1) return;
    incoming.starting = true;
    standbyAudio.currentTime = trip.music[incoming.cue.track].startAt || 0;
    standbyAudio.volume = 0;
    standbyAudio.play().then(() => {
      if (state.incoming !== incoming) return;
      incoming.started = true; incoming.starting = false; adjustMusic();
    }).catch(() => { if (state.incoming === incoming) incoming.starting = false; });
  }
  function syncIncoming() {
    const cue = nextMusicCue();
    if (!cue || state.index < cue.index - (cue.fadeFrames || 2)) return;
    prepareIncoming(cue);
    if (timeToCue(cue) <= 3) startIncoming();
  }
  function commitIncoming(cue) {
    if (!state.incoming?.started || state.incoming.cue.track !== cue.track) return false;
    const outgoing = audio; audio = standbyAudio; standbyAudio = outgoing;
    state.incoming = null; state.track = cue.track; state.trackReady = true; state.finalLoop = false;
    standbyAudio.pause(); standbyAudio.removeAttribute('src'); standbyAudio.load();
    showTrackCredit(cue.track);
    return true;
  }
  function updateMusic() {
    if (!hasMusic) return;
    const song = trip.music[state.track];
    if (!state.trackReady || !state.playing) return;
    syncIncoming();
    const elapsed = Math.max(0, audio.currentTime - (song.startAt || 0));
    if (song.maxPlay && elapsed >= song.maxPlay && !audio.paused) audio.pause();
    adjustMusic();
  }
  function adjustMusic() {
    ui.musicState.textContent = state.muted ? 'OFF' : 'ON';
    ui.music.setAttribute('aria-label', state.muted ? 'Unmute sound' : 'Mute sound');
    if (!hasMusic) return;
    const song = trip.music[state.track];
    const elapsed = Math.max(0, audio.currentTime - (song.startAt || 0));
    let volume = 1, oldGain = 1, newGain = 0;
    const incoming = state.incoming;
    if (incoming) {
      const cue = incoming.cue;
      const fadeStart = Math.max(0, cue.index - (cue.fadeFrames || 2));
      const fadeDuration = playlist.slides.slice(fadeStart, cue.index).reduce((sum, slide) => sum + slide.duration, 0);
      const remaining = timeToCue(cue);
      const lead = Math.min(3, fadeDuration);
      if (remaining > lead) oldGain = 0.65 + 0.35 * clamp((remaining - lead) / Math.max(0.001, fadeDuration - lead));
      else if (incoming.started) {
        const overlap = clamp((lead - remaining) / Math.max(0.001, lead));
        oldGain = 0.65 * Math.cos(overlap * Math.PI / 2); newGain = Math.sin(overlap * Math.PI / 2);
        const combined = Math.max(1, oldGain + newGain); oldGain /= combined; newGain /= combined;
      } else oldGain = 0.65;
    } else if (song.maxPlay) oldGain *= clamp((song.maxPlay - elapsed) / 3);
    if (song.fadeIn) volume *= clamp(elapsed / song.fadeIn);
    if (state.resyncAt) volume *= clamp((performance.now() - state.resyncAt) / 1000);
    if (state.finalLoop) volume *= Math.min(1, elapsed / 3);
    // The music bows out across the closing card instead of stopping dead.
    const current = playlist.slides[state.index];
    if (current?.kind === 'closing') volume *= clamp((current.duration - slideElapsed()) / 5);
    if (state.track === trip.music.length - 1 && Number.isFinite(audio.duration)) volume *= clamp((audio.duration - audio.currentTime) / 3);
    // Music drops (to zero, or the clip's own musicLevel) only while a clip whose sound leads is audibly playing.
    // Eased (about half a second) so the music dips under voices and comes back smoothly.
    // A clip turned down on purpose (wind) leaves the music at full volume.
    const quietClip = (current?.clipVolume ?? 1) < 0.3;
    const target = state.ducked ? state.duckLevel : state.video && !state.video.muted && !state.video.paused && !quietClip ? 0.7 : 1;
    const now = performance.now();
    const step = Math.min(1, (now - (state.gainAt || now)) / 500);
    state.gainAt = now;
    state.videoGain = state.videoGain == null || !state.playing ? target : state.videoGain + (target - state.videoGain) * step;
    const videoFactor = state.videoGain;
    audio.volume = clamp(volume * oldGain * videoFactor);
    standbyAudio.volume = clamp(newGain * videoFactor);
    audio.muted = standbyAudio.muted = state.muted;
  }
  if (hasMusic) {
    for (const element of [audio, standbyAudio]) {
      element.addEventListener('loadedmetadata', () => {
        if (element === audio) startTrack();
        else if (state.incoming && timeToCue(state.incoming.cue) <= 3) startIncoming();
      });
      element.addEventListener('canplay', () => {
        if (element === audio && state.playing && element.paused) startTrack();
        else if (element === standbyAudio && state.incoming && timeToCue(state.incoming.cue) <= 3) startIncoming();
      });
      element.addEventListener('ended', () => {
        if (element !== audio || state.track !== trip.music.length - 1) return;
        state.finalLoop = true; audio.currentTime = trip.music[state.track].startAt || 0;
        if (state.playing) audio.play().catch(() => {});
      });
    }
    setTrack(0, false);
  }

  // The map's flights run with the show: from the start when its slide
  // begins playing, frozen on pause, and complete when reached while paused.
  function syncMap() {
    const svg = state.layer?._map;
    if (!svg || typeof svg.pauseAnimations !== 'function') return;
    if (reducedMotion) { svg.setCurrentTime(30); svg.pauseAnimations(); return; }
    if (!state.playing) {
      if (!svg._started) svg.setCurrentTime(30);
      svg.pauseAnimations(); return;
    }
    if (!svg._started) { svg._started = true; svg.setCurrentTime(0); }
    svg.unpauseAnimations();
  }

  // ---------- Playback ----------
  async function playVideo() {
    const video = state.video;
    if (!video || !state.playing || video._starting || !video.paused) return;
    video._starting = true;
    watchVideo(video, 8000);
    state.ducked = false; adjustMusic(); // keep music audible while the clip buffers
    try {
      await video.play();
    } catch (error) {
      if (state.video !== video || !state.playing || error.name === 'AbortError') return;
      if (!video.muted) {
        // Still blocked with sound: play silently rather than show a still.
        console.warn('Video sound blocked; playing muted:', error.name, error.message);
        video.muted = true;
        try { await video.play(); } catch (retry) { console.warn('Muted video playback blocked:', retry.name); }
      }
    } finally {
      video._starting = false;
    }
  }
  async function decodeImage(img) {
    try { await img.decode(); } catch (_) { /* A broken asset must not stop navigation. */ }
  }
  function discardLayer(layer) {
    if (layer._discarded) return;
    layer._discarded = true;
    layer._cleanup?.();
    if (layer._video?._layer === layer) releaseVideo(layer._video);
    layer._video = null;
    layer.remove();
  }
  function activateSlide(index, slide, layer, initial) {
    cancelAnimationFrame(state.raf);
    if (state.video) { state.video.pause(); }
    state.video = null; state.ducked = false; state.remaining = 0;
    const old = state.layer;
    const previousIndex = state.index;
    state.index = index; state.layer = layer; state.video = layer._video || null;
    if (hasMusic) {
      const cue = playlist.musicCues.findLast(item => item.index <= index);
      const jumped = !initial && (index < previousIndex || index > previousIndex + 1);
      if (cue && (cue.track !== state.track || jumped || (index === 0 && !initial))) {
        const offset = playlist.slides.slice(cue.index, index).reduce((sum, item) => sum + item.duration, 0);
        if (!jumped && index === cue.index && !commitIncoming(cue)) setTrack(cue.track);
        else if (jumped || index !== cue.index) setTrack(cue.track, true, offset);
      }
    }
    layer.classList.remove('preparing');
    ui.chooser.hidden = state.begun || index > 0;
    theater.classList.toggle('showing-launch', !state.begun && index === 0);
    adjustMusic();
    const placeChange = Boolean(slide.stamp) || slide.kind === 'closing';
    if (initial) { layer.style.opacity = '1'; if (old && old !== layer) discardLayer(old); }
    else {
      // The outgoing frame stays fully visible underneath until the incoming
      // one is opaque, so a dissolve never shows black. Timers (not only
      // animation frames, which pause in a hidden window) retire old layers,
      // so decoded 4K photos never pile up in memory.
      const enter = () => {
        if (layer._entered) return;
        layer._entered = true;
        layer.classList.add('enter', placeChange ? 'place' : slide.run ? 'quick' : 'dissolve');
      };
      requestAnimationFrame(enter);
      setTimeout(enter, 60);
      if (old) setTimeout(() => {
        discardLayer(old);
        if (state.layer === layer) prefetchVideo(index + 1);
      }, placeChange ? 1000 : 700);
    }
    const chapter = chapterOf(slide);
    ui.current.textContent = String(index + 1).padStart(3, '0');
    ui.chapter.textContent = slide.opening ? 'Welcome' : slide.kind === 'map' ? 'The Route' :
      slide.kind === 'closing' ? 'Salamat' : slide.kind === 'credits' ? 'Credits' : chapter.title;
    ui.kicker.textContent = chapter.number ? `STOP ${two(chapter.number)} · ${chapter.subtitle.toUpperCase()}` : 'PHILIPPINES · DECEMBER 2025';
    syncMap();
    syncTicker(slide);
    ui.date.textContent = formatDate(slide.date);
    ui.loading.hidden = true;
    updateChapterButtons();
    if (state.playing) {
      if (state.video) setTimeout(playVideo, initial ? 0 : 300);
      else schedule(slide.duration * 1000);
    }
    updateProgress();
    prefetch(index + 1);
  }
  function show(index, { initial = false } = {}) {
    if (index < 0 || index >= playlist.slides.length) return;
    const request = ++state.transitionId;
    clearTimer();
    state.ended = false;
    ui.loading.hidden = true;
    if (state.video) state.video.pause();
    if (state.pendingLayer) discardLayer(state.pendingLayer);
    state.pendingLayer = null; state.pendingIndex = null;
    const slide = playlist.slides[index];
    const layer = makeLayer(slide);
    layer.classList.add('preparing');
    stage.append(layer);
    if (initial) { activateSlide(index, slide, layer, true); return; }
    state.pendingLayer = layer; state.pendingIndex = index;
    Promise.all([...layer.querySelectorAll('.media-frame img')].map(decodeImage)).then(() => {
      if (request !== state.transitionId) return;
      state.pendingLayer = null; state.pendingIndex = null;
      activateSlide(index, slide, layer, false);
    });
  }
  function prefetch(start) {
    // A short rolling window; large decoded photos can exhaust an iPad's memory.
    const keep = new Set();
    for (let offset = 0; offset < 3; offset++) {
      const slide = playlist.slides[start + offset];
      if (!slide) break;
      const sources = slide.kind === 'pair' ? slide.items.map(item => item.src) :
        slide.kind === 'video' ? [slide.poster] : slide.src ? [slide.src] : [];
      for (const src of sources) {
        keep.add(src);
        if (!imagePreloads.has(src)) {
          const image = new Image(); image.src = src; imagePreloads.set(src, image);
          if (offset === 0) image.decode().catch(() => {});
        }
      }
    }
    for (const key of imagePreloads.keys()) if (!keep.has(key)) imagePreloads.delete(key);
    prefetchVideo(start);
  }
  function prefetchVideo(start) {
    const slide = playlist.slides.slice(start, start + 3).find(item => item.kind === 'video');
    if (!slide || videoPool.some(video => video._source === slide.src)) return;
    const spare = videoPool.find(video => video !== state.video && !video._layer);
    if (spare) loadVideo(spare, slide);
  }

  function play() {
    if (state.playing) return;
    // Opened from the Home Screen icon: go straight to picture-and-titles only.
    if (standalone && !presentation) setPresentation(true);
    if (state.ended) { returnToStart(); }
    state.playing = true; state.begun = true;
    ui.chooser.hidden = true; ui.mode.hidden = true;
    theater.classList.remove('showing-launch');
    ui.playIcon.textContent = 'Ⅱ'; ui.play.setAttribute('aria-label', 'Pause slideshow');
    shell.classList.remove('is-paused');
    syncMap();
    unlockVideoPool();
    if (hasMusic) {
      if (audio.readyState >= 1) startTrack();
      else audio.play().catch(error => { if (error.name !== 'AbortError') ui.musicState.textContent = 'TAP'; });
      if (!state.incoming && trip.music.length > 1) {
        // Unlock the second audio element inside the same gesture (iOS).
        const unlock = standbyAudio;
        unlock.src = songUrl(1); unlock.volume = 0;
        unlock.play().then(() => { if (!state.incoming && unlock === standbyAudio) { unlock.pause(); unlock.removeAttribute('src'); unlock.load(); } })
          .catch(() => { if (!state.incoming && unlock === standbyAudio) { unlock.removeAttribute('src'); unlock.load(); } });
      }
      if (state.incoming?.started) standbyAudio.play().catch(() => {});
    }
    if (state.pendingLayer) { /* The outgoing frame stays up until the next one is decoded. */ }
    else if (state.video) {
      // A tap may lift a mute that Safari forced on an earlier attempt.
      state.video.muted = !clipHasSound(playlist.slides[state.index]);
      playVideo();
    } else schedule(state.remaining || playlist.slides[state.index].duration * 1000);
    updateProgress();
  }
  function pause() {
    if (!state.playing) return;
    if (state.timer) state.remaining = Math.max(100, state.remaining - (performance.now() - state.slideStarted));
    clearTimer(); state.playing = false; cancelAnimationFrame(state.raf);
    if (state.video) { clearVideoWatchdog(state.video); state.video.pause(); }
    audio.pause(); standbyAudio.pause();
    shell.classList.add('is-paused');
    syncMap();
    ui.mode.hidden = false;
    ui.playIcon.textContent = '▶'; ui.play.setAttribute('aria-label', 'Play slideshow');
  }
  function togglePlay() { state.playing ? pause() : play(); }
  function endRide() {
    // The closing card stays up, with its own "ride it again" button.
    pause(); state.ended = true;
    ui.fill.style.width = '100%'; ui.marker.style.left = '100%';
  }
  function next() {
    const index = state.pendingIndex ?? state.index;
    if (index + 1 >= playlist.slides.length) endRide(); else show(index + 1);
  }
  function returnToStart() {
    pause(); audio.pause(); standbyAudio.pause(); cancelIncoming();
    state.begun = false; state.remaining = 0;
    if (hasMusic) setTrack(0, false);
    show(0, { initial: false });
  }
  function previous() {
    const index = Math.max(0, (state.pendingIndex ?? state.index) - 1);
    if (index === 0) returnToStart(); else show(index);
  }
  function jump(index) {
    if (index === 0) returnToStart(); else show(index);
  }

  // ---------- Chapter menu (top bar) ----------
  // One button per place; jumps to that chapter's first frame in the current show.
  function updateChapterButtons() {
    const current = playlist.slides[state.pendingIndex ?? state.index]?.chapter ?? 0;
    ui.nav.querySelectorAll('button').forEach(button => {
      const active = Number(button.dataset.chapter) === current;
      button.classList.toggle('active', active);
      if (active) button.setAttribute('aria-current', 'true'); else button.removeAttribute('aria-current');
    });
  }
  function buildChapterButtons() {
    ui.nav.replaceChildren();
    playlist.chapters.forEach(chapter => {
      const button = document.createElement('button'); button.type = 'button'; button.dataset.chapter = chapter.number;
      button.title = chapter.subtitle;
      button.innerHTML = `<span class="chapter-num">${chapter.number ? two(chapter.number) : '✈'}</span><strong></strong>`;
      button.querySelector('strong').textContent = chapter.number ? chapter.title : 'Route';
      button.addEventListener('click', () => {
        if (chapter.index === 0) { returnToStart(); return; }
        state.begun = true; ui.chooser.hidden = true; theater.classList.remove('showing-launch');
        show(chapter.index);
      });
      ui.nav.append(button);
    });
    updateChapterButtons();
  }
  buildChapterButtons();

  function switchMode(mode) {
    if (state.playing || mode === playlist.mode) return;
    state.transitionId++;
    clearTimer(); cancelAnimationFrame(state.raf); audio.pause(); standbyAudio.pause();
    if (state.pendingLayer) discardLayer(state.pendingLayer);
    if (state.layer) discardLayer(state.layer);
    state.pendingLayer = null; state.pendingIndex = null; state.layer = null; state.video = null;
    imagePreloads.clear();
    videoPool.forEach(releaseVideo);
    playlist = mode === 'full' ? fullPlan : quickPlan;
    state.begun = false; state.index = 0; state.remaining = 0; state.ended = false;
    if (hasMusic) setTrack(0, false);
    updateModeUi(); buildChapterButtons();
    show(0, { initial: true });
  }

  // ---------- Album ----------
  const album = {
    root: $('album'), rail: $('albumChapters'), grid: $('albumGrid'), title: $('albumTitle'), all: $('albumAll'),
    lightbox: $('lightbox'), media: $('lightboxMedia'), label: $('lbLabel'), chapter: 0, items: [], at: 0
  };
  // One entry per photo or clip, in show order, with its original slide index.
  const albumEntries = trip.slides.flatMap((slide, originalIndex) => {
    if (['closing', 'credits', 'map'].includes(slide.kind)) return [];
    const base = { originalIndex, chapter: slide.chapter, kind: slide.kind === 'video' ? 'video' : 'photo' };
    if (slide.kind === 'pair') return slide.items.map(item => ({ ...base, ...item, kind: 'photo' }));
    return [{ ...base, id: slide.id, src: slide.src, thumb: slide.thumb, poster: slide.poster, w: slide.w, h: slide.h, name: slide.name,
      rating: slide.rating, date: slide.date, duration: slide.duration, caption: slide.caption, fullOnly: slide.fullOnly }];
  });
  function albumVisible() {
    const showAll = album.all.checked;
    return albumEntries.filter(entry => entry.chapter === album.chapter && (showAll || ((entry.rating ?? 3) >= 3 && !entry.fullOnly)));
  }
  function renderAlbum() {
    album.rail.querySelectorAll('button').forEach(b => b.classList.toggle('active', Number(b.dataset.chapter) === album.chapter));
    const chapter = trip.chapters[album.chapter];
    album.items = albumVisible();
    const dates = album.items.map(entry => entry.date).filter(Boolean).sort();
    const when = dates.length ? (formatDate(dates[0]).slice(0, 6) === formatDate(dates.at(-1)).slice(0, 6) ? formatDate(dates[0]) :
      `${formatDate(dates[0])} – ${formatDate(dates.at(-1))}`) : '';
    album.title.innerHTML = `<span class="k">${chapter.number ? `STOP ${two(chapter.number)}` : 'THE ROUTE'}</span><h2></h2><p></p>`;
    album.title.querySelector('h2').textContent = chapter.title;
    album.title.querySelector('p').textContent = [chapter.subtitle, when, `${album.items.length} frames`].filter(Boolean).join(' · ');
    album.grid.replaceChildren();
    album.items.forEach((entry, i) => {
      const button = document.createElement('button'); button.type = 'button';
      button.className = `thumb${(entry.rating ?? 3) < 3 ? ' low' : ''}`;
      const ratio = entry.w / entry.h;
      button.style.width = `${Math.round(170 * ratio)}px`; button.style.flexGrow = String(ratio);
      const img = document.createElement('img'); img.loading = 'lazy'; img.src = entry.thumb; img.alt = entry.caption || chapter.title;
      button.append(img);
      if (entry.kind === 'video') {
        const badge = document.createElement('span'); badge.className = 'badge'; badge.textContent = `▶ ${durationLabel(entry.duration)}`;
        button.append(badge);
      }
      button.addEventListener('click', () => openLightbox(i));
      album.grid.append(button);
    });
    $('albumMain').scrollTop = 0;
  }
  function buildAlbumRail() {
    album.rail.replaceChildren();
    trip.chapters.forEach((chapter, number) => {
      const button = document.createElement('button'); button.type = 'button'; button.dataset.chapter = number;
      button.innerHTML = `<span class="num">${chapter.number ? two(chapter.number) : '✈'}</span><span><strong></strong><small></small></span>`;
      button.querySelector('small').textContent = chapter.subtitle;
      button.querySelector('strong').textContent = chapter.title;
      button.addEventListener('click', () => { album.chapter = number; renderAlbum(); });
      album.rail.append(button);
    });
  }
  buildAlbumRail();
  function openAlbum() {
    pause();
    album.chapter = playlist.slides[state.index]?.chapter ?? 0;
    album.all.checked = playlist.mode === 'full';
    album.root.hidden = false; renderAlbum();
  }
  function closeAlbum() { closeLightbox(); album.root.hidden = true; }
  function openLightbox(i) {
    album.at = (i + album.items.length) % album.items.length;
    const entry = album.items[album.at];
    album.media.querySelector('video')?.pause();
    album.media.replaceChildren();
    if (entry.kind === 'video') {
      const video = document.createElement('video');
      video.src = entry.src; video.poster = entry.poster; video.controls = true; video.playsInline = true; video.autoplay = true;
      album.media.append(video);
    } else album.media.append(photoImage(entry.src, entry.caption || 'Trip photograph'));
    album.label.textContent = [entry.name, entry.caption, formatDate(entry.date), `${album.at + 1} / ${album.items.length}`].filter(Boolean).join(' · ');
    album.lightbox.hidden = false;
  }
  function closeLightbox() {
    album.media.querySelector('video')?.pause();
    album.media.replaceChildren(); album.lightbox.hidden = true;
  }
  function playFromAlbum() {
    const entry = album.items[album.at];
    let index = playlist.slides.findIndex(slide => slide.originalIndex === entry.originalIndex);
    if (index < 0) index = playlist.slides.findIndex(slide => slide.originalIndex > entry.originalIndex);
    if (index < 0) index = playlist.slides.length - 1;
    closeAlbum();
    state.begun = true; ui.chooser.hidden = true; theater.classList.remove('showing-launch');
    show(index);
    play();
  }
  ui.albumBtn.addEventListener('click', openAlbum);
  $('albumClose').addEventListener('click', closeAlbum);
  album.all.addEventListener('change', renderAlbum);
  $('lbPrev').addEventListener('click', () => openLightbox(album.at - 1));
  $('lbNext').addEventListener('click', () => openLightbox(album.at + 1));
  $('lbClose').addEventListener('click', closeLightbox);
  $('lbPlay').addEventListener('click', playFromAlbum);

  // ---------- Controls ----------
  ui.quick.addEventListener('click', () => switchMode('quick'));
  ui.full.addEventListener('click', () => switchMode('full'));
  ui.mode.addEventListener('click', () => switchMode(playlist.mode === 'quick' ? 'full' : 'quick'));
  ui.play.addEventListener('click', togglePlay);
  ui.next.addEventListener('click', next);
  ui.prev.addEventListener('click', previous);
  ui.progress.addEventListener('click', event => {
    const box = ui.progress.getBoundingClientRect();
    const fraction = clamp((event.clientX - box.left) / box.width);
    jump(Math.min(playlist.slides.length - 1, Math.floor(fraction * playlist.slides.length)));
  });
  ui.music.addEventListener('click', () => {
    state.muted = !state.muted;
    if (state.video) {
      // Unmuting here is inside a tap, which Safari allows.
      state.video.muted = !clipHasSound(playlist.slides[state.index]);
    }
    adjustMusic();
    if (hasMusic && !state.muted && state.playing && audio.paused) audio.play().catch(() => {});
  });
  let presentation = false;
  const standalone = navigator.standalone === true ||
    window.matchMedia('(display-mode: fullscreen), (display-mode: standalone)').matches;
  // iPhone/iPad Safari cannot hide its own bars for a web page; a Home Screen
  // web app can. Offer that once, in Safari only.
  if (isIOS && !standalone) {
    let dismissed = false;
    try { dismissed = localStorage.getItem('philippines-home-hint') === 'dismissed'; } catch (_) { /* storage may be blocked */ }
    if (!dismissed) {
      const hint = document.createElement('div'); hint.className = 'home-hint';
      hint.innerHTML = '<span>For true full screen: tap <b>Share</b> <span aria-hidden="true">⬆︎</span> then <b>Add to Home Screen</b>, and open the show from its icon.</span><button type="button" aria-label="Dismiss">×</button>';
      hint.querySelector('button').addEventListener('click', () => {
        hint.remove();
        try { localStorage.setItem('philippines-home-hint', 'dismissed'); } catch (_) { /* fine */ }
      });
      theater.append(hint);
    }
  }
  function setPresentation(active) {
    presentation = active;
    document.documentElement.classList.toggle('presentation', active);
    resumeAfterPresentationChange();
  }
  function resumeAfterPresentationChange() {
    setTimeout(() => { if (state.playing && !state.pendingLayer && state.video?.paused) playVideo(); }, 200);
  }
  // While the show plays (or in fullscreen) the pointer hides after 2 s without movement.
  let cursorTimer = 0;
  const immersive = () => state.playing || Boolean(document.fullscreenElement || document.webkitFullscreenElement) ||
    document.documentElement.classList.contains('presentation');
  function wakeCursor() {
    document.documentElement.classList.remove('cursor-hidden');
    clearTimeout(cursorTimer);
    cursorTimer = setTimeout(() => {
      if (immersive() && $('album').hidden) document.documentElement.classList.add('cursor-hidden');
    }, 2000);
  }
  ['mousemove', 'mousedown', 'keydown'].forEach(type => document.addEventListener(type, wakeCursor, { passive: true }));
  document.addEventListener('fullscreenchange', wakeCursor);
  document.addEventListener('webkitfullscreenchange', wakeCursor);
  document.addEventListener('fullscreenchange', resumeAfterPresentationChange);
  document.addEventListener('webkitfullscreenchange', resumeAfterPresentationChange);
  ui.fullscreen.addEventListener('click', async () => {
    if (presentation) { setPresentation(false); return; }
    if (document.fullscreenElement || document.webkitFullscreenElement) {
      const exit = document.exitFullscreen || document.webkitExitFullscreen;
      if (exit) await exit.call(document);
      return;
    }
    const root = document.documentElement;
    const request = root.requestFullscreen || root.webkitRequestFullscreen;
    if (request) { try { await request.call(root); return; } catch (_) { /* iPhone: fall back below. */ } }
    setPresentation(true);
  });
  stage.addEventListener('click', () => { if (presentation) setPresentation(false); });
  document.addEventListener('keydown', event => {
    if (event.target instanceof HTMLButtonElement && event.code === 'Space') return;
    if (!album.root.hidden) {
      if (event.code === 'Escape') album.lightbox.hidden ? closeAlbum() : closeLightbox();
      if (!album.lightbox.hidden && event.code === 'ArrowRight') openLightbox(album.at + 1);
      if (!album.lightbox.hidden && event.code === 'ArrowLeft') openLightbox(album.at - 1);
      if (event.code === 'KeyA') closeAlbum();
      return;
    }
    if (['ArrowRight', 'ArrowLeft', 'Space', 'KeyF', 'KeyM', 'KeyA', 'Escape'].includes(event.code)) event.preventDefault();
    if (event.code === 'ArrowRight') next();
    if (event.code === 'ArrowLeft') previous();
    if (event.code === 'Space') togglePlay();
    if (event.code === 'KeyF') ui.fullscreen.click();
    if (event.code === 'KeyM') ui.music.click();
    if (event.code === 'KeyA') openAlbum();
  });
  // Test hook for automated Safari checks.
  window.__show = { state, get playlist() { return playlist; }, show, next, play, pause, switchMode };
  // ?mode=quick|full&frame=N opens paused on a given frame (review and testing).
  const params = new URLSearchParams(location.search);
  if (params.get('mode') === 'quick') switchMode('quick');
  const startFrame = Math.min(playlist.slides.length - 1, Math.max(0, Number(params.get('frame')) || 0));
  if (startFrame) { state.begun = true; ui.chooser.hidden = true; }
  show(startFrame, { initial: true });
})();
