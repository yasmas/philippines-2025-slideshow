(() => {
  'use strict';
  // Derive the Full or Quick playlist from the trip manifest. Quick drops
  // media rated below 3; a portrait pair keeps its good half alone; a chapter
  // stamp on a dropped slide moves to the chapter's first kept slide.
  const FIXED = new Set(['map', 'credits', 'closing']);
  function build(trip, mode) {
    const quick = mode === 'quick';
    const slides = [];
    trip.slides.forEach((original, originalIndex) => {
      let slide = { ...original, originalIndex };
      if (quick && !FIXED.has(original.kind) && !original.fixed) {
        if (original.kind === 'pair') {
          const items = original.items.filter(item => (item.rating ?? 3) >= 3);
          if (!items.length) return;
          if (items.length === 1) {
            slide = { ...slide, ...items[0], kind: 'photo', items: undefined,
              motion: { mode: 'zoom-in', scale: 1.025 }, duration: Math.max(3.5, original.duration - 1.5), originalIndex };
          }
        } else if ((original.rating ?? 3) < 3 || original.fullOnly) return;
      }
      slides.push(slide);
    });
    const chapters = [];
    trip.chapters.forEach((chapter, number) => {
      const index = slides.findIndex(slide => slide.chapter === number);
      if (index < 0) return;
      chapters.push({ ...chapter, number, index });
      const stamped = trip.slides.find(slide => slide.chapter === number && slide.stamp);
      if (stamped && !slides.some(slide => slide.chapter === number && slide.stamp)) {
        slides[index] = { ...slides[index], stamp: stamped.stamp,
          duration: Math.max(slides[index].kind === 'video' ? 0 : 5.5, slides[index].duration) };
      }
    });
    const musicCues = (trip.musicCues || []).filter(cue => !(quick && cue.fullOnly)).map(cue => {
      const index = slides.findIndex(slide => slide.originalIndex >= cue.index);
      return { ...cue, index: index < 0 ? slides.length - 1 : index };
    });
    return { slides, chapters, musicCues, mode,
      duration: slides.reduce((total, slide) => total + slide.duration, 0) };
  }
  window.PH_PLAYBACK_PLAN = build;
})();
