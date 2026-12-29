/* Minimal working main.js: copy to web/main.js to prove the pipeline, then replace with the real video.
   Shows the pattern every video follows: anchors from the lyrics, scenes as pure functions of time, cue sheet, start(). */
"use strict";
const K = CMV.setup({ w: 480, h: 270 });
const { D, L, BEATS, W, H, ctx, px, ell, text, hsl, pulse, beatIdx, nBeats, bands, lyricBar, bigWord, crt, sfx, S, E } = K;

/* 1. anchors: name the moments the video hangs on, taken from the lyric timings (never hard-code seconds) */
const A = { firstLine: S(0), lastLine: E(L.length - 1), end: D.dur };
sfx(A.firstLine, "start", 0.5);

/* 2. scenes: each draws the whole frame for song time t */
function intro(t) {
  px(0, 0, W, H, "#080418");
  const n = Math.min(12, nBeats(0, t));
  for (let i = 0; i < n; i++) ell(40 + i * 36, 135, 10 + (i === n - 1 ? pulse(t) * 8 : 0), 10, hsl(i * 30));
  text("GET READY", W / 2, 60, 4, "#fff", { center: true });
}
function body(t) {
  px(0, 0, W, H, hsl(beatIdx(t) * 40, 60, 10));
  const sp = bands(t); sp.forEach((v, i) => px(20 + i * 28, 220 - v * 120, 22, v * 120, hsl(i * 22 + t * 60)));
  bigWord(t, 0, L.length - 1, 70);
}

/* 3. one render function picks the scene, then overlays lyrics and finishing */
CMV.start({
  total: A.end, songOffset: 0,
  render: t => { if (t < A.firstLine) intro(t); else body(t); lyricBar(t); crt(); },
});
