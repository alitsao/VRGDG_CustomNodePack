---
name: code-music-video
description: Make a complete music video (or lyric video, visualizer, or short animated clip) for a song using only code - an HTML canvas page animated in JavaScript, synced to the song's beats and sung words, rendered frame by frame to an MP4. No AI video model is used; an image model is used only if the user asks for images. Use this whenever the user gives a song (file path or link), with or without lyrics and a style, and wants a video for it, or asks for a "code-drawn", "HTML", "JS", "canvas", "pixel art", "retro", "arcade", "Windows 95-style", "lyric" or "no video model" music video. Also use it to revise or re-render one of these videos.
---

# Code-drawn music videos

For a production that also uses MiniMax H3 footage, use the [H3 music-video prompt guide](../vrgdg-h3-music-video/references/music-video-prompt-guide.md) to plan the generated shots.

A song goes in; a finished MP4 comes out. The picture is a web page that draws every frame from code, so a 3-minute
video renders in about a minute and can be revised and re-rendered as often as needed. The work is mostly creative:
choosing a concept that fits the song, then choreographing it to the lyrics and beats.

Scripts are in `scripts/` next to this file. Run the Python ones with a Python that has `librosa`, `stable_whisper`
(stable-ts), `numpy` and `PIL` (ComfyUI's embedded Python has all four) and `capture.mjs` with Node 18+.

## What to get from the user

Only the song is required. Use what they give and decide the rest yourself; they usually want to be surprised.

- **Song:** a local file, or a link to download. If a link fails, ask for the file.
- **Lyrics:** if given, they make timing far more accurate. If absent, the transcription is used.
- **Style or theme:** the song's genre, a visual idea, things to include or avoid.
- **Images:** generate still images only if the user says so. Otherwise everything is drawn in code.
- **Length:** default to the whole song. For a shorter cut use `--start/--end` in analyze.py, ending on a phrase.

## Workflow

1. **Create the project.** `python scripts/new_project.py "<folder>" "<song>" ["<lyrics file>"]`
   Put it beside the user's other video projects, named after the song. Write `lyrics.txt` yourself if the lyrics came
   in the chat: one sung line per row, in song order, section tags removed, spoken intro/outro lines included.
2. **Separate the vocals (recommended).** `python scripts/stems.py "<folder>"` uses the Demucs node in a running ComfyUI.
   Skip it if ComfyUI is unavailable; alignment then runs on the full mix and needs more checking.
3. **Analyze.** `python scripts/analyze.py "<folder>"` (set `PYTHONIOENCODING=utf-8` on Windows).
   It prints every line with its time and marks suspicious ones with `<<`.
   - Compare flagged lines with `logs/transcript.txt`. The aligner stretches a line across an instrumental gap; the
     plain transcript usually has the true time. Put fixes in `pins.json` (`{"12": [93.44, 96.30]}`) and run again.
   - Read the whole table once: it is the song's structure (intro length, verses, choruses, breaks, outro).
4. **Design the video** (next section), then write `web/main.js` on top of `web/engine.js`.
5. **Check frames as you go.** `node scripts/capture.mjs "<folder>" 3 12.5 40` writes `logs/test_<t>.png`;
   `python scripts/montage.py "<folder>" m1 2 3 12.5 40` tiles them into `logs/m1.jpg` to view. Sample every scene,
   including the first and last second, and fix what you see before the full render.
6. **Sound effects (optional).** `python scripts/sfx_synth.py "<folder>"` writes chiptune effects; place them in main.js
   with `sfx(time, "coin", 0.6)`. Keep them sparse and quiet: they decorate the song, they must not fight it.
7. **Render and mix.** `node scripts/capture.mjs "<folder>"` then `python scripts/mix.py "<folder>" Song_Title`.
   Result: `final/Song_Title.mp4`, 1920x1080. Sample frames from the final file before reporting.
8. **Report.** Say what happens in each section, what you could not verify (you cannot hear: sync by ear, effect
   levels, any line whose timing rests on the aligner alone), and how to preview (`web/index.html`, click to play).

## Designing the video

Spend real thought here; it decides whether the video is good.

- **One strong concept.** Pick a visual world that fits the song's subject and genre and can carry the whole length:
  a game being played, a desktop being used, a TV channel, a comic, a machine. `references/concepts.md` has a bank of
  worlds and what each needs. Mixing unrelated ideas reads as a slideshow.
- **Make the lyrics literal.** Go line by line and give each one something to see: the thing it names appears, the
  action it describes happens, on the word. "Hit the power-up" lands the power-up on the word "power". This is what
  makes it feel like a music video instead of a visualizer.
- **Map the structure.** Verses carry the story and change scene; choruses are the loudest, most colourful moments
  and may repeat a visual idea with escalation; instrumental breaks need their own scene (a bonus stage, a
  screensaver, a loading bar); the intro sets up the world and the outro closes it (power on / power off, title /
  credits).
- **Everything moves to the music.** Things appear, jump, flash and count on beats; word-level events use word times.
  Something should change on screen at least every bar. Use `pulse(t)` for beat-reactive size and brightness.
- **Keep the lyrics visible.** A karaoke bar (`lyricBar`) or an in-world equivalent (a text file being typed, a
  subtitle on a TV) plus big single words on choruses (`bigWord`).
- **Fill long gaps.** Intros over about 10 s and breaks over about 8 s need planned content, or trim the intro with
  `--start`.

## Writing main.js

Read `assets/main_example.js` first (30 lines, shows the whole pattern) and the header of `assets/engine.js` for the
helper list. Start with `assets/main_example.js` and the concept patterns in `references/concepts.md`.

Rules that keep the render correct:

- **A frame is a pure function of time.** `render(t)` must draw the same picture for the same `t` whatever was drawn
  before, because frames are rendered offline and test frames are sampled in any order. Keep no state between frames;
  for anything that accumulates (a trail, a filling bar, a simulation) recompute it from `t`, or precompute it once at
  load. Use `rng(seed)` for randomness, never `Math.random()`.
- **Derive every time from the data.** Build an anchors object from lyric lines and words (`S(i)`, `E(i)`,
  `wordT(i, /word/, fallback)`, `beatAfter(t)`) and drive scenes from it. Hard-coded seconds break the moment the song
  is re-cut or re-aligned.
- **Choose the canvas size for the look.** 480x270 gives chunky pixel art (scaled 4x, crisp); 960x540 suits interfaces
  and small text (2x); 1920x1080 with `--smooth` for clean vector-style graphics.
- **Use the bitmap font for pixel looks.** Canvas text is always anti-aliased and looks soft when scaled up; `text()`
  stays crisp. It is upper case only.
- **Draw original art.** Invent the characters, logos, product names and interfaces. Evoke an era or a genre without
  copying a real company's logo, mascot, UI artwork or a real game's sprites.
- **Size things to be seen.** After 4x scaling a 12-pixel character is tiny on a phone; main characters want about
  30 px of height at 480x270, and important text scale 2 or more.

## When the user asks for images

Write `images.json` and run `python scripts/gen_images.py "<folder>"` (needs the user's ComfyUI with the VRGDG Video
Builder). Put the images inside the world as objects (photos in a viewer window, posters, cards, a slideshow on a
screen) instead of full-frame backgrounds, and give them the same treatment as the rest (`--look retro` adds grain and
a dithered palette). Keep prompts free of readable text and logos. Load them with `loadImages([...])` and draw with
`image(name, x, y, w, h)`.

For voices or realistic sound effects from a paid service, use it only if the user offers it or agrees; the bundled
synthesized effects need no service.

## Checks before delivering

- The page reported no errors during capture (`page errors: 0`).
- Test frames cover every scene and both ends; nothing overlaps unreadably and nothing important is cut off.
- Lyric lines flagged by analyze.py were pinned or confirmed against the transcript.
- The final file's length matches the song (plus any intro before it) and sampled frames match the test frames.
