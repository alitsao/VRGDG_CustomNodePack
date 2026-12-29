/* code-music-video starter kit. Load after data.js and before main.js.
   Everything here is deterministic: a frame is a pure function of time, so it can be rendered offline in any order.

   const K = CMV.setup({ w: 480, h: 270 });          // canvas size: 480x270 = pixel art (4x to 1080p), 960x540 = UI look (2x)
   const { ctx, px, text, beatIdx, pulse, L, S, E } = K;
   ... draw scenes with K's helpers ...
   CMV.start({ total: D.dur, songOffset: 0, render: t => { scene(t); } });   // t = video time in seconds
*/
"use strict";
const CMV = (() => {
  const D = window.D, L = D.lines, BEATS = D.beats, FPS = D.fps || 30;
  const cv = document.getElementById("cv");
  let ctx = null, W = 0, H = 0;

  /* ---- maths ---- */
  function rng(seed) { let a = seed >>> 0; return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v)), lerp = (a, b, p) => a + (b - a) * p;
  const ease = p => { p = clamp(p, 0, 1); return p * p * (3 - 2 * p); };
  const hsl = (h, s = 100, l = 60) => `hsl(${((h % 360) + 360) % 360},${s}%,${l}%)`;

  /* ---- timing (song seconds) ---- */
  function beatIdx(t) { let lo = 0, hi = BEATS.length; while (lo < hi) { const m = (lo + hi) >> 1; if (BEATS[m] <= t) lo = m + 1; else hi = m; } return lo - 1; }
  const pulse = (t, k = 7) => { const i = beatIdx(t); return i < 0 ? 0 : Math.exp(-k * (t - BEATS[i])); };      // 1 on the beat, decaying
  const beatAfter = t => BEATS[Math.min(beatIdx(t - 0.03) + 1, BEATS.length - 1)];                              // next beat at or after t
  const beatsFrom = a => BEATS.filter(b => b >= a - 0.02);
  const nBeats = (a, t) => Math.max(0, beatIdx(t) - beatIdx(a - 0.02));                                         // beats landed in [a, t]
  const S = i => L[i].start, E = i => L[i].end;
  const wordT = (li, re, fallback) => { const w = L[li].words.find(x => re.test(x.w)); return w ? w.start : fallback; };   // when a word is sung
  const lineAt = (t, lead = 0.08, tail = 0.9) => { let li = -1; for (let i = 0; i < L.length; i++) if (t >= L[i].start - lead && t < L[i].end + tail) li = i; return li; };
  const wordAt = (li, t) => { let w = null; for (const x of L[li].words) if (t >= x.start - 0.03) w = x; return w; };
  const frame = t => clamp(Math.floor(t * FPS), 0, D.rms.length - 1);
  const level = t => D.rms[frame(t)] || 0, onset = t => (D.onset || [])[frame(t)] || 0, bands = t => D.spec[frame(t)] || [];

  /* ---- drawing ---- */
  function px(x, y, w, h, c) { ctx.fillStyle = c; ctx.fillRect(Math.round(x), Math.round(y), Math.round(w), Math.round(h)); }
  function ell(cx, cy, rx, ry, c) { ctx.fillStyle = c; for (let y = -ry; y <= ry; y++) { const w = Math.round(rx * Math.sqrt(Math.max(0, 1 - (y * y) / (ry * ry)))); ctx.fillRect(Math.round(cx - w), Math.round(cy + y), w * 2, 1); } }   // crisp pixel ellipse
  function sprite(rows, pal, x, y, sc = 1, flip = false) {       // rows: strings, "." = empty; pal: {char: colour}
    x = Math.round(x); y = Math.round(y); const w = rows[0].length;
    for (let r = 0; r < rows.length; r++) for (let c = 0; c < w; c++) { const ch = rows[r][flip ? w - 1 - c : c]; if (ch !== ".") { ctx.fillStyle = pal[ch]; ctx.fillRect(x + c * sc, y + r * sc, sc, sc); } }
  }

  /* ---- 5x7 bitmap font (crisp at any integer scale; canvas text is always anti-aliased) ---- */
  const G = {}, FONT = {
    A: "0E11111F111111", B: "1E11111E11111E", C: "0E11101010110E", D: "1E11111111111E", E: "1F10101E10101F", F: "1F10101E101010", G: "0E11101711110F", H: "1111111F111111",
    I: "0E04040404040E", J: "0702020202120C", K: "11121418141211", L: "1010101010101F", M: "111B1515111111", N: "11191513111111", O: "0E11111111110E", P: "1E11111E101010",
    Q: "0E11111115120D", R: "1E11111E141211", S: "0F10100E01011E", T: "1F040404040404", U: "1111111111110E", V: "11111111110A04", W: "11111115151B11", X: "11110A040A1111",
    Y: "11110A04040404", Z: "1F01020408101F", 0: "0E11131519110E", 1: "040C040404040E", 2: "0E11010204081F", 3: "1E01010E01011E", 4: "02060A121F0202", 5: "1F101E0101110E",
    6: "0608101E11110E", 7: "1F010204080808", 8: "0E11110E11110E", 9: "0E11110F01020C", ".": "00000000000C0C", ",": "00000000000408", "!": "04040404040004", "?": "0E110102040004",
    "'": "04040800000000", "-": "0000001F000000", ":": "000C0C000C0C00", ">": "08040201020408", "<": "02040810080402", "+": "0004041F040400", "/": "01010204081010", "=": "00001F001F0000",
    "(": "02040808080402", ")": "08040202020408", "*": "00150E1F0E1500", "%": "19190204081313", "#": "0A0A1F0A1F0A0A", "^": "000A1F1F0E0400" };   // "^" is a heart
  for (const k in FONT) G[k] = FONT[k].match(/../g).map(h => parseInt(h, 16));
  function drawStr(s, x, y, sc, c) { ctx.fillStyle = c; for (let i = 0; i < s.length; i++) { const g = G[s[i]]; if (!g) continue; for (let r = 0; r < 7; r++) for (let b = 0; b < 5; b++) if ((g[r] >> (4 - b)) & 1) ctx.fillRect(x + i * 6 * sc + b * sc, y + r * sc, sc, sc); } }
  const tw = (s, sc = 1) => String(s).length * 6 * sc - sc;
  /* text(s, x, y, scale, colour, {center, shadow: colour|null, rainbow: hueOffset}) - upper case only */
  function text(s, x, y, sc = 1, c = "#fff", o = {}) {
    s = String(s).toUpperCase(); if (o.center) x -= tw(s, sc) / 2; x = Math.round(x); y = Math.round(y);
    if (o.shadow !== null) drawStr(s, x + sc, y + sc, sc, o.shadow || "#000");
    if (o.rainbow !== undefined) for (let i = 0; i < s.length; i++) drawStr(s[i], x + i * 6 * sc, y, sc, hsl(o.rainbow + i * 28)); else drawStr(s, x, y, sc, c);
  }

  /* ---- lyrics ---- */
  function lyricBar(t, o = {}) {           // karaoke line along the bottom: sung words light up
    const li = lineAt(t); if (li < 0) return; const sc = o.scale || 1, ws = L[li].words, s = ws.map(w => w.w.toUpperCase()).join(" ");
    let x = Math.round(W / 2 - tw(s, sc) / 2); const y = o.y ?? H - 12 * sc;
    px(0, y - 5 * sc, W, 17 * sc, o.band || "rgba(0,0,0,0.72)");
    for (const w of ws) { const u = w.w.toUpperCase(); drawStr(u, x + sc, y + sc, sc, "#000"); drawStr(u, x, y, sc, t >= w.start - 0.03 ? (o.sung || "#ffe040") : (o.unsung || "#8890b0")); x += (u.length + 1) * 6 * sc; }
  }
  function bigWord(t, a, b, y, o = {}) {   // the word being sung right now (lines a..b), as large as fits
    for (let i = a; i <= b; i++) { if (t < L[i].start - 0.03 || t > L[i].end + 0.25) continue; const w = wordAt(i, t); if (!w) return;
      const s = w.w.replace(/[^A-Za-z0-9'!?-]/g, "").toUpperCase(), sc = clamp(Math.floor((W * 0.9) / (s.length * 6)), 2, o.max || 7), fresh = t - w.start < 0.07;
      text(s, W / 2, y - sc * 3.5 + (fresh ? -3 : 0), sc, "#fff", fresh ? { center: true, shadow: "#ff2080" } : { center: true, rainbow: t * 300, shadow: "#200030" }); }
  }

  /* ---- finishing ---- */
  function crt(o = {}) {                   // scanlines + vignette
    ctx.fillStyle = `rgba(0,0,0,${o.lines ?? 0.14})`; for (let y = 0; y < H; y += 2) ctx.fillRect(0, y + 1, W, 1);
    const g = ctx.createRadialGradient(W / 2, H / 2, H * 0.5, W / 2, H / 2, H * 1.1); g.addColorStop(0, "rgba(0,0,0,0)"); g.addColorStop(1, `rgba(0,0,0,${o.vignette ?? 0.45})`); ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
  }
  const images = {}; let pending = 0, started = false;
  function loadImages(names, dir = "img", ext = ".png") { for (const n of names) { pending++; const im = new Image(); im.onload = im.onerror = () => { pending--; if (started && !pending) window.ready = true; }; im.src = `${dir}/${n}${ext}`; images[n] = im; } return images; }
  function image(n, x, y, w, h) { const im = images[n]; if (im && im.naturalWidth) ctx.drawImage(im, Math.round(x), Math.round(y), Math.round(w), Math.round(h)); else px(x, y, w, h, "#446"); }

  /* ---- sound cue sheet: K.sfx(videoSeconds, "coin", 0.6) -> mixed in by mix.py ---- */
  const SFX = []; window.SFX_EVENTS = SFX;
  const sfx = (t, name, gain = 1) => SFX.push({ t: +t.toFixed(3), name, gain });

  function setup(o = {}) {
    W = cv.width = o.w || 480; H = cv.height = o.h || 270; ctx = cv.getContext("2d"); ctx.imageSmoothingEnabled = false;
    return { D, L, BEATS, FPS, W, H, cv, ctx, rng, clamp, lerp, ease, hsl, beatIdx, pulse, beatAfter, beatsFrom, nBeats, S, E, wordT, lineAt, wordAt,
      level, onset, bands, px, ell, sprite, G, drawStr, tw, text, lyricBar, bigWord, crt, loadImages, image, sfx };
  }
  /* start({ total, songOffset, render }): total = video length in seconds; songOffset = seconds of video before the song starts;
     render(t) draws the frame for video time t. Opened normally, the page plays live with web/mix.mp3 after a click. */
  function start(o) {
    const total = o.total, off = o.songOffset || 0;
    window.FPS = FPS; window.SONG_OFFSET = off; window.TOTAL_FRAMES = Math.round(total * FPS);
    const draw = t => { ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; ctx.imageSmoothingEnabled = false; o.render(t); };
    window.renderFrame = i => draw(i / FPS);
    started = true; if (!pending) window.ready = true;
    if (!/capture/.test(location.search)) {
      const au = new Audio("mix.mp3"); let playing = false;
      const go = () => { if (!playing) { playing = true; au.play(); } }; addEventListener("click", go); addEventListener("keydown", go);
      const loop = () => { draw(playing ? Math.min(au.currentTime, total - 0.01) : (o.poster ?? 1)); requestAnimationFrame(loop); }; loop();
    }
  }
  return { setup, start };
})();
