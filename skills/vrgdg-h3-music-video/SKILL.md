---
name: vrgdg-h3-music-video
description: Create a lyric-synced music video for a supplied song using MiniMax H3 through the VRGDG Video Builder Agent API. Supports story, storyboard-gag, roaming singer, and band performance videos. Uses word-timed lyric cues, stem-driven playing, scene review or an unattended two-pass queue, masked latent continuation, frame-exact splicing, optional spoken lines, and a final edit with sync checks and a social kit.
---

# VRGDG H3 music video (supplied song, story-driven)

This skill turns a song, its lyrics, the user's character sheets and location images, and a brief into a finished,
checked music video in the Video Builder. Claude does every step through the Builder's Agent API and writes every
prompt itself.

For a performance video that alternates band scenes with story scenes, use `references/playbook-stage-and-party.md`. Build the spec from `assets/spec_template.py`.

Start prompt planning with [MiniMax H3 prompting for music videos](references/music-video-prompt-guide.md). Use its mode-specific opening, audio routing and coverage guidance before assembling prompts.

**Use other skills instead for:**
- a short film where H3 generates the voices: **vrgdg-h3-film**;
- small Builder chores (list projects, render one scene): **vrgdg-builder-api**.

This skill is for music videos where **the supplied song is the soundtrack** and the singer lip-syncs to it.

## Files

**Scripts** (`scripts/`, Python 3.9+; run with ComfyUI's `python_embeded/python.exe`). Every script takes
`--work <work folder>`, and `--project <id>` to target another project, such as an alternates copy.

| Script | Does |
|---|---|
| `check_inputs.py` | song and lyrics, ComfyUI and the API, model and LoRA installed, ffmpeg, Demucs, ElevenLabs account, Windows sleep → READY / NOT READY |
| `ref_sheets.py` | labelled contact sheets of the reference folders, for viewing many images at once |
| `split_stems.py` | Demucs vocals and vocal-free song (GPU, ~15 s) |
| `elevenlabs.py` | `test`, `voices` (Voice Library search), `stt` (Scribe word timing), `tts` (Eleven v4), `sfx`, `check` (transcribe takes) |
| `align_lyrics.py` | official lyrics + Scribe words → `lyrics_timed.json` (full-track times); lists repeats the lyrics file lacks |
| `vocal_activity.py` | where the vocal stem is really active (held notes, ad-libs, gaps) |
| `build_track.py` | intro + song + outro → `audio/full_track.wav` and `audio/full_track_no_vocals.wav` |
| `setup_project.py` | creates the project, applies config settings, attaches the track, prints the effective settings |
| `setup_refs.py` | `refs.json` → Reference Builder cards (characters, outfit/prop cards, locations) |
| `setup_timeline.py` | `timeline.json` → scenes, and the timed SRT lyrics; flags boundaries that cut a word |
| `shot_lyrics.py` | per scene and per shot: the words sung and their windows; `--draft` prints ready-to-edit cues |
| `build_prompts.py` | `spec.py` → six-section prompts with checks; `--apply` saves the prompts, picture order, scene fields and per-scene settings |
| `render_queue.py` | renders scenes one at a time (vocal-free audio where planned), backs up old takes, writes QA sheets, logs |
| `render_guarded.py` | **the normal way to render:** `--phase draft` (pass 1, for review), `finalize` (pass 2 of the latest draft) or `full`; clears RAM/VRAM first, memory guard, vocal-gated audio, draft index |
| `drive_queue.py` | self-driving queue for unattended runs: drafts, or draft + finalize with retries and the out-of-memory ladder |
| `set_h3.py` | change keys in one scene's own settings (continuation, seed, ref_image_size) without dropping the rest |
| `vocal_gate.py` | a render-only song with the lead vocal removed in given windows, so an on-screen non-singer can't lip-sync it |
| `splice_scene.py` | swap edited clips into a finished film, or append an ending, frame-exactly (instead of stitch overlays) |
| `qa_sheet.py`, `cut_sheet.py` | 12-frame take sheet; end-of-N / start-of-N+1 cut sheets |
| `frame_check.py` | doubled-frame check on finished takes (12 fps shown as 24 looks choppy and is invisible on QA sheets); run on every finalized take |
| `stitch.py` | Builder stitch plus delivery checks (duration, black and frozen frames, no fade-in, overview, sync); `--check-only` |
| `sync_check.py` | every scene's audio offset in the final (expect 0 ms) |
| `duplicate_project.py` | a safe copy for experiments (works around the duplicate route's empty-session and no-audio quirks) |
| `social_kit.py` | poster reference images in order, plus `facts.json` for the posts |

**References** (read when you reach that step):

| File | Covers |
|---|---|
| `references/playbook-stage-and-party.md` | Stage blocking, story scenes, and lessons from the render and QA process |
| `references/prompt-writing.md` | **the prompt method (the example + the example):** sections, pictures, locations, the acting line, shots and the first frame, lyric cues, silent faces, stage scenes, storyboards, endings, wording traps, the read-before-render check |
| `references/story-and-scenes.md` | the three video shapes (narrator gags, performance, story), stems, scene lengths and boundaries, joins, test scenes, batch order |
| `references/audio-and-lyrics.md` | stems, Scribe alignment, ElevenLabs rules, intro and outro lines and effects, track building |
| `references/builder-api.md` | every endpoint used, the settings, and ten API quirks with fixes |
| `references/qa-and-fixes.md` | the draft loop, how to review takes, the re-roll policy, every failure seen and its fix, edits after the stitch, delivery checks, the report |
| `references/continuation-alternates.md` | joining scenes with masked latent continuation (a whole scene, or one spliced shot), and alternates in a copy |
| `references/social-kit.md` | the poster prompt, YouTube, Reddit and short posts |

**Assets:**

| File | What it is |
|---|---|
| `config_example.json` | work-folder config (see builder-api.md for example presets) |
| `spec_template.py` | the documented spec format, with one example of each scene type |
| `refs_example.json`, `timeline_example.json`, `lines_example.json`, `sfx_example.json`, `track_plan_example.json` | example input files |
| `report_template.md`, `handoff_template.md` | templates for the end report and the handoff file |

## Ground rules

- **The user owns ComfyUI.** Never start, stop or restart it, and never cancel a job you didn't start. Run one GPU
  job at a time, only when it's idle (render_queue.py waits for that).
- **Never change the LLM** loaded in LM Studio; this skill doesn't need one.
- **Only the API writes Builder project files.** Never edit `vrgdg_builder_session.json` (reading it is fine). Your
  own files go in the work folder `<project>/_claude_work/`.
- **Never crop, mask or edit the user's reference images.** When a sheet leaks something (instruments, a second
  jacket), show them the frames and ask for a corrected sheet. They can make one quickly. Meanwhile, render scenes
  that don't use that sheet.
- **Ask before:**
  - replacing a timeline that has renders;
  - deleting anything;
  - working in the project they treat as theirs, when you'd normally use a copy.
- **Autonomy:** if the user goes to bed and says "don't stop till it's done", don't ask again. Finish, follow the
  re-roll budget, and report.
- **Two ways to run; the user picks:**
  - **Review mode** (the user is here and wants to check takes, or says "draft only"): render pass-1 drafts, show
    each one and wait for their word, finalize only what they approve. Side renders in a copy count too.
  - **Unattended mode** (overnight or "run them all, don't stop"): no draft reviews. `drive_queue.py --phase both`
    drafts and finalizes every scene in one go; you review the finished takes afterwards, run one re-roll queue
    within the budget they set, stitch, and leave a review list for the morning. Don't ask questions, don't wait.
  - If it's unclear which they want, ask once before starting.
- **Read the whole built prompt before every render.** If anything is wrong, stop (even a render already running)
  and fix it without asking (prompt-writing.md section 20).
- **Never queue renders the user didn't ask for,** and run one GPU job at a time, clearing RAM/VRAM before each
  (render_guarded.py). When they're away and said to keep going, the queue must drive itself (drive_queue.py, started
  with run_in_background so its end notifies you); the GPU must never sit idle waiting for your next turn.
- **Positive-only prompts.** H3 draws what is named. The checker blocks negative words.
- **Describe only what is in view.** Off-screen details, feet in a waist-up shot, a voice-only character's look: H3
  draws them anyway.
- **Never fade the film in from black at the start** (other fades are fine).
- **Speech model:** ElevenLabs Eleven v4 (`eleven_v4`), using the key and index from config.
- **Question vs. task:** a question gets an answer, not an edit. Only change files when asked to.

## Workflow

### 0. Shell and Python
- **Python:** use the embedded one, `<ComfyUI>/python_embeded/python.exe`.
- **Paths:** in Git Bash, pass Python `C:/path/to/project` paths, not `/c/path/to/project`.
- **Writing files from the shell:** write JSON files from Python, because heredocs mangle backslashes. Write longer
  scripts with the Write tool rather than heredocs.
- **Long jobs:** start them with the Bash tool's `run_in_background` (never a bare `&`: no notification arrives and
  the GPU sat idle for 50 minutes on the example), and watch a done-file or `logs/render.log` with the Monitor tool
  (`tail -n 0 -f ... | grep -E --line-buffered "saved|ERROR|queue done"`). Re-arm it when it expires after 30 minutes.
  After a notification, start the next job in the same turn.

### 1. Inputs, and what's missing (before the user leaves)
1. **Check the files:** list the song, lyrics, character and location folders, prompt examples and the ElevenLabs key
   file. Run `check_inputs.py`, plus `ffprobe` on the song.
2. **Look at every reference:** run `ref_sheets.py` into the scratchpad, then Read the sheets. Identify each
   character (the singer is whoever the user names). Note instruments or props on the sheets: they will leak into
   scenes.
3. **Read the user's prompt examples.** They define the location modes (prompt-writing.md section 4).
4. **Reply quickly,** in a few lines: what's there, what's missing, and the defaults you'll use if they don't answer
   (intro and outro voices, scene lengths, instrument handling). Then keep working.

### 2. Work folder
- **Create the Builder project first** (step 4 writes `project_folder` to config), then make
  `<project>/_claude_work/` with `source/` (copies of every input file, so the project survives the originals
  moving), `audio/`, `prompts/`, `qa/`, `logs/` and `takes/`.
- **Config:** copy `assets/config_example.json` to `config.json` and fill it in. Copy the model, steps and LoRA from
  what the user asked for, or from their last project (`GET /projects/<id>/settings`).

### 3. Audio (references/audio-and-lyrics.md)
```
split_stems.py source/song.wav audio/stems/song_vocals.wav audio/stems/song_no_vocals.wav
elevenlabs.py --work W stt audio/stems/song_vocals.wav audio/stt/vocals_scribe.json
align_lyrics.py --work W --words audio/stt/vocals_scribe.json        (fix lyrics.txt repeats, rerun)
vocal_activity.py audio/stems/song_vocals.wav --offset <intro s>
```
**Optional spoken intro and outro:**
```
elevenlabs.py voices --accent british --age young --gender male
elevenlabs.py tts lines.json audio/voice
elevenlabs.py sfx sfx.json audio/sfx
elevenlabs.py check audio/voice/*.mp3 audio/sfx/*.mp3
```
**Then the track:** `build_track.py --work W`.

### 4. Builder project, cards, timeline
```
setup_project.py --work W                 (settings + audio/full_track.wav; check the printed settings)
setup_refs.py --work W                    (refs.json: characters, *_off sheets, prop cards, locations)
setup_timeline.py --work W --dry-run      (read the table: lengths, words per scene, boundary warnings)
setup_timeline.py --work W
```

### 5. Scene plan (references/story-and-scenes.md)
- **Shape first:** narrator gags (the example), performance (the example) or story (the party performance example). Ask the user, and ask for the
  expression style (cute or big mugging).
- **Story beats or gags:** map them onto the song's sections, one gag per scene, the singer on screen where she
  sings; stage scenes follow the stems (who leads, who plays, where the backing vocals are).
- **Scenes 6.5–12 s, never over 12 s.** Plan joins (masked continuation) and an ending after the song if the last
  shot would cut off mid-play.
- **Each scene gets:** its cast (only who is on screen), variant (stage or not), location and mode, audio type
  (`full`, `inst` or `dialogue`), lighting phrase and summary.
- **Props:** decide when each one enters the story.

### 6. Prompts (references/prompt-writing.md, the core of this skill)
1. **Write `spec.py`** (format: assets/spec_template.py). The acting line only (no style, lighting or camera boilerplate); a stage map with
   exact counts; per-scene location clauses that name only who is there; fixed text-only extras as constants;
   storyboard cards for hard gags.
2. **Get the cue text:** `shot_lyrics.py --work W --draft` gives each shot's exact words and window.
3. **Fill in each shot:** the opening framing stated as the first frame, camera move, blocking in frame
   directions, the action as visible steps, a `{sung}` lyric cue with two emotions and `<i>` stress, concrete facial
   acting, lips-pressed lines and a gaze target for every silent person, continuity wording on later shots.
4. **Build and check:** `build_prompts.py --work W` must show no PROBLEM. Read every WARN (lyric mismatches, small
   faces while singing, an opening anchored on someone else, face-colour words). Then **read each built prompt file
   top to bottom** (prompt-writing.md section 20). Fix, then rebuild.
5. **Apply:** `build_prompts.py --work W --apply all`. That saves prompts, picture order, scene fields, and full
   per-scene settings where feedforward is on (scenes over `feedforward_over_seconds`).

### 7. Test drafts, then the batch
- **Read every built prompt in full first** (prompt-writing.md section 20).
- **Test first:** draft 4 representative scenes (a gag or story scene, a full stage scene, a bandmate without the
  singer, a storyboard scene): `render_guarded.py --work W --phase draft 3 9 13 6`. Review them with the user
  before queuing the rest. This is where sheet leaks, clones and flat acting show up.
- **Then the batch:** in review mode, drafts (`drive_queue.py --phase draft ...`) the user checks before finalizing;
  in unattended mode, draft + finalize in one go (`--phase both`), reviewed by you afterwards. Queue scenes that
  don't depend on a pending decision first.
- **Timing:** Estimate the remaining run from recent drafts and finals. Account for longer scenes and retakes.

### 8. Review every take (references/qa-and-fixes.md)
- **Every take:** Read its QA sheet as soon as it's saved (zoom on faces and the first frames when it matters). In
  review mode show the user and finalize only what they approve; in unattended mode review the finished takes when
  the queue ends and re-roll the clear failures yourself.
- **User notes:** fix the prompt (read it all again), draft again, show them. When they say "stop", stop at once.
- **Fix ahead:** fix the same wording in every scene not yet rendered.
- **Budget:** whatever the user sets (the example overnight: 1 re-roll); then keep the best take on `logs/watch_list.txt`.
- **Logs:** verdicts in `logs/review.txt`, re-rolls in `logs/reroll_list.txt`, every draft in `logs/draft_index.json`.
  Old takes are in `takes/` and `rendered_scene_videos_backup/`.

### 9. Cuts, stitch, checks, edits
```
cut_sheet.py --work W        (read every sheet: positions, props, who's present, extras' looks)
stitch.py --work W           (or --check-only <final> to re-check)
splice_scene.py --work W --film FINAL.mp4 --out FINAL_v2.mp4 23=edited.mp4 [--append ending.mp4]
```
Expect the duration to match the track, no black or frozen stretches, frame 0 a real picture, and sync 0 ms in
every scene. Read the overview sheet. Swap edited scenes in with splice_scene.py, never with stitch overlays (they
add a frame per insert). Bad joins between scenes: masked continuation (continuation-alternates.md A).

### 10. Continuation alternates (optional; references/continuation-alternates.md)
Run `duplicate_project.py` to make the copy, write `spec_alt.py`, then
`build_prompts.py --spec spec_alt.py --project <copy> --apply ...`, then `render_queue.py --project <copy>` (in
order), then `stitch.py --project <copy>`. Save the alternates with `NOTES.md`.

### 11. Report and social kit
- **Report:** write `_claude_work/REPORT.md` (assets/report_template.md). Give the user the final's path and length,
  the re-rolls, the watch list (worst first), the alternates, and any API problems as offered fixes.
- **Social kit (when asked):** run `social_kit.py`, then write the four text files (references/social-kit.md). Ask
  for the band or artist name and offer a censored title.

## Talking with the user during a long run

- **After each finished take:** one or two sentences on what's on screen and the verdict. When a re-roll is needed,
  say why and what changes.
- **Answer questions plainly:** how the vocal-free track works, why scenes render out of order, what a tool does.
- **Do user corrections first,** fixing every scene they affect. Save each correction as a rule in the handoff file.
- **Keep `_claude_work/HANDOFF.md` current** (assets/handoff_template.md) during runs longer than an hour, and offer
  it when the context is getting long.
