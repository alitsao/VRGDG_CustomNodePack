---
name: vrgdg-surprise-music-video
description: Create an original, candid music video in ComfyUI using H3 Image start frames, timed lyric cues, Image to Video + Ref Images, two-step review drafts, and two-pass final renders. Use when asked to surprise the user with a concept or to direct intimate handheld performance scenes from their song or brief. Runs with its own render graphs and can generate a song with YuE2 when needed.
---

# Surprise music video

One person, one real-feeling situation, filmed by someone walking along with her. Every scene opens on a candid
detail such as a hand, boots, a back or a place. The moving camera finds the performer and the sung phrase.

Read before the matching step, every time:
- `references/sheets_and_start_frames.md` before writing any H3 Image prompt
- `references/video_prompts.md` before writing any video prompt

The [music video prompt guide](../vrgdg-h3-music-video/references/music-video-prompt-guide.md) is available when the companion H3 Music Video skill is installed. This skill supplies the opening through its own graph, where `<Picture 1>` is the first separate reference.

## Two rules above everything

1. **The user's input always wins** over this file, over Claude's ideas and over the defaults. Use what they give
   (song, lyrics, sheet, place, style, length, age, partner, settings) exactly; fill only what is missing.
   A later message beats an earlier one. When they ask for one change, change only that and keep the seed.
2. **Develop a fresh concept.** Use `past_projects.py` when the user wants to avoid repeating themes from the configured project library. Write each scene from the current song and brief.

## Defaults, only where the user gave nothing

| | |
|---|---|
| singer | one woman, 25, original face and outfit made for this song; no facial piercings; nobody else sings |
| song | YuE2, about 3 minutes (2:40 to 3:20), English |
| pictures | H3 Image: 1 character sheet, then 1 start frame per scene; places from words only, no location pictures |
| scenes | about 10 s (7 to 12), 1 to 3 shots, each scene in its own new spot of one believable world |
| look | candid, realistic, handheld, natural light with a visible source; no filters, grading or fades (the user adds them) |
| mode | drafts first (below) |
| draft | Singularity v1.3 + PiH3 2-step LoRA, 2 steps, 1280x704 |
| final | "25/4": pass 1 25 steps with Self-Refine and no LoRA, pass 2 4 steps at 0.30 with the turbo 8-step LoRA, 1920x1080 |

## Modes

- **Drafts first (default).** Claude decides and reviews everything up to the start frames by itself, shows them, and
  goes on. Then **one draft at a time**: render, look at it, show it with an honest list of its flaws, wait for the OK,
  next scene. Finals start only when the user says so.
- **"Let me pick":** 5 different ideas per scene (never 5 seeds of one prompt), `frames.py pick`, wait for the JSON.
- **"Do all the drafts" / the user is going away:** draft every scene, review each one, fix clear failures (at most 3
  versions), then stop and wait for approval. Never start finals on drafts they have not seen.
- **"Skip the drafts" / "straight to final":** only when the user says it. Put `"skip_drafts": true` in project.json
  and run `render.py WORK final`. Estimate the total from recent comparable renders when available.
- **Surprise me** means no questions: invent it, say the idea in a few lines, and start. Ask only when something truly
  blocks (for instance the ElevenLabs key is missing).

Being told "don't render" or "not yet" beats every mode. A question gets an answer, not a render.

## Scripts

Run the scripts with the Python environment for your ComfyUI setup. Set `COMFYUI_DIR` to the ComfyUI installation and `VRGDG_NODE_PACK` if the node pack is installed outside its usual custom-nodes directory. `COMFYUI_URL` and `COMFYUI_OUTPUT_DIR` override the default server URL and output folder. Use a new work directory such as `output/<Title>/_claude_work`. Install FFmpeg and make it available on PATH.

For alignment, set `ELEVENLABS_API_KEY` or `ELEVENLABS_KEY_FILE`. Set `YUE2_ROOT` if your YuE2 files are outside the node’s default location. On Windows, set `COMFYUI_LAUNCHER` to your local launcher if you want the runner to recover an unavailable ComfyUI process. Set `VRGDG_PROJECT_LIBRARY` only if you want the project history helper to include a separate local project folder.


| script | does |
|---|---|
| `past_projects.py` | what was made before |
| `song.py WORK make / use / stems` | YuE2 takes, the chosen or supplied song, Demucs stems |
| `timing.py WORK take / align / cuts / cues` | rate a take, Scribe + Forced Alignment, scene cuts, word times and held notes per scene |
| `frames.py WORK IDS / grid / pick` | H3 Image sheets and start frames, side-by-side review, the user's picking page |
| `check_prompts.py WORK [N]` | finds the prompt mistakes made before |
| `render.py WORK draft / approve / final` | drafts, the user's OK, finals; `--check` builds without rendering |
| `stitch.py WORK` | the finished film under the real song |

`render.py` freezes each scene version (prompt, frame, refs, audio) in `WORK/scenes/sNN_vV`, keeps one seed per scene,
clears memory around every render, retries, uses the configured Windows launcher for recovery, skips what is done (run it again to resume)
and never overwrites a finished file. A file `WORK/STOP` ends a run before its next render.
**To test or look, use `--check` only.** `draft` and `final` without it render for real.

## Project files

`project.json`: `{"title", "seed_base": YYYYMMDD number, "song_style", "refs": ["full path of the picked sheet"], "skip_drafts": false}`

`plan.json`: `{"scenes": [{"n": 1, "start": 0.0, "end": 9.8, "area": "spot and action in a few words", "frame": "s0101_00001_.png", "v": 1}]}`
plus, only when a scene needs it: `"props": [pictures]`, `"mute": [[A, B]]`, `"hold": [A, B, C]`, `"extra": 0.75`, `"seed"`.
Video prompts: `WORK/video_prompts/sNN_vV.txt`. Any change means a new `v` and a new prompt file.

`NOTES.md`: the user's words, the concept, singer, the spot list. `HANDOFF.md`: state, decisions, known flaws and the
next step, updated after every approval, so a new chat can go on from it.

## Steps

### 1. Idea
Think of at least five concepts that differ in kind (where, when, why she is there, what is at stake, how it ends),
drop the first obvious ones and anything near a past project, and take the one with the best mix of: a hook that fits
in one sentence, one world with 18 or more different spots, many small things for her hands to do, its own light, and
a reason she sings to whoever is filming. Give her a small arc: a want, a turn, an ending that answers the opening.
Realistic and filmable beats epic. Extra people only if the story needs them, seen as hands, backs or passing shapes.

### 2. Lyrics and song
- Lyrics serve the feeling and never narrate the pictures; the video never acts the words out. Conversational lines,
  a hook people remember, one image nobody expects. No line or phrase from earlier songs. At most 4 repeats of a hook in a row.
- About 28 to 34 sung lines with section headers (`[Verse]`, `[Pre-Chorus]`, `[Chorus]`, `[Bridge]`, `[Outro]`), repeats written out.
- `song_style`: genre, era, tempo, instruments, and the voice (age, tone, delivery). No artist names.
- `song.py make` 2 or 3 seeds, `timing.py take` each. Choose by words heard, length, shape and a real ending; note why.
- **YuE2 may skip or change lines.** Put what is really sung in `lyrics.txt` (keep the original as `lyrics_written.txt`).
- `song.py use`, `song.py stems`, `timing.py align`, `timing.py cuts`. A user's own song starts at `song.py use`.
  If `cuts` puts a cut on a held note, move it or plan the next scene so her mouth is hidden while the note rings.

### 3. Scene plan
One row per scene in `plan.json` and NOTES.md: spot, what she does, what the first picture shows, how the camera gets
to her face, how it ends. Check the whole list:
- **A new spot every scene**, all in the same world with the same time and light logic, in an order a person could
  walk. Coming back to a room means another corner or side of it, described fresh, so nothing has to match.
- **She always does something.** Scenes where she only sits or stands were boring. One clear action a scene, using a
  thing that is there; small, physical, a little surprising; nothing dangerous or undignified, no drinking while singing.
- First pictures vary: no two in a row with the same body part, angle or distance. Instrumental parts get no singing.
- Louder music means more movement. The last scene is an ending, not one more scene.

### 4. Character sheet
Follow the reference file. Render one, look, reword and render again until it is right. The picked file goes into
`project.json` refs. One sheet only: no separate face, hand or nail pictures of things the sheet already shows.

### 5. Start frames
Follow the reference file. One per scene, reviewed by Claude one by one and then side by side. Reword and re-render
every flawed one before any video. Then show the user the grid, say which ones are weak, and go on (or wait if they asked to choose).

### 6. Drafts
1. `timing.py WORK cues N`, write the prompt per the reference file, `check_prompts.py WORK N`, read the whole prompt once more as if filming it.
2. `render.py WORK draft N`. Read the draft sheet and the end sheet it prints and judge by the list in the video reference.
   A clear failure is fixed and rendered again before the user sees it, with the reason in one line.
3. Open the video (`Invoke-Item`), give the full path, say what happens in each shot and list the flaws honestly,
   including ones that may or may not go away in the final. Ask for the verdict.
4. On OK: `render.py WORK approve N`, update HANDOFF.md, next scene. Small flaws the user accepts go on the "check in the final" list.

### 7. Finals
`render.py WORK final --check`, then on the user's word `render.py WORK final` in the background. If they are there
or asked for it, one status line every 20 minutes with 12-hour times. If they are away, also start a check that wakes
you when `render.log` says FAILED or stops growing: the GPU never waits for Claude. Afterwards look at every final's
sheets, go through the "check in the final" list, show the results, and re-render nothing without asking.
A final is a new 25-step render, so details can differ from the draft, for better or worse. Say so, don't promise.

### 8. Film
`stitch.py WORK`, check the start, all joins and the end, open it, finish HANDOFF.md with both paths and what is not perfect.

## Standing rules

- Never load, unload or switch models in LM Studio. Stop only programs and jobs you started, by their own id.
- Never edit a finished picture with H3 Image (it degrades): reword the prompt, keep the seed, render fresh.
- Never crop or change the user's own pictures without asking.
- Keep the user's name, email and project details out of prompts and web requests. No real artists' names or likenesses.
- The content is for adults and by default not sexual; everyone in it is clearly an adult.
- Say plainly what was rendered, what was skipped and what is not good.
