---
name: vrgdg-auto-music-video
description: Create a complete original music video from a short brief using YuE2 and MiniMax H3 in VRGDG Video Builder. Develop the song, lyrics, cast, locations, and storyboard. Split stems, align lyrics, generate character sheets and start frames, write lyric-synced Image plus Reference to Video prompts, run the two-pass queue, and deliver stitched plain and FX edits with optional beat markers.
---

# Auto music video

The user gives one line ("create a sexy music video with a female singer") and maybe a few custom details. Claude
makes **everything**: concept, story, lyrics, song, characters, places, every image and every video, and finishes
with two stitched videos. Anything the user specifies overrides the defaults below. The current brief always wins
over this file and over earlier projects.

Start from the reusable `scripts/plan_frames_template.py` and `scripts/plan_template.py` and write original scenes for the current song.
When anyone has more than one outfit, also use `references/multi_outfit_method/multi_outfit_template.py` and section 6b.

Scripts (`scripts/`, run with `the configured ComfyUI Python`, WORK = the work folder):

| script | does |
|---|---|
| `config.py` | paths, ElevenLabs key file, `project.json` loader, the graph check defaults |
| `song.py WORK SEED...` / `--pick SEED` | YuE2 takes; pick -> SONG.mp3/.wav + render_audio.wav (+3 s pad) |
| `stems.py WORK` | VRGDG_GetStems (htdemucs_ft) -> stems/vocals, drums, bass, other .wav |
| `lyric_timing.py take/full/scenes` | Scribe a take for the song pick; full-song Scribe + Forced Alignment; per-scene Scribe + Forced Alignment |
| `plan_frames_template.py` | -> WORK/plan_frames.py: sheets (exact approved wording) + one start frame per scene -> frames.json |
| `plan_template.py` | -> WORK/plan.py: cards, scenes, shots, lyric lines from scene_align -> plan.json |
| `runner.py WORK` | self-driving draft/finalize queue, memory freed around every render, OOM retries, graph check |
| `watcher.py WORK MIN LOG...` | exits (so Claude wakes) on crash (relaunches ComfyUI), FAILED/OOM, idle, WATCH_DONE |
| `viewer.py WORK [N...]` | Optional local draft viewer |
| `fx_stitch.py WORK fx / stitch / plain` | the FX preset FX on copies; frame-exact stitches cropped to 1920x1080 |
| `hit_markers.py WORK --bpm N` | CapCut FX markers: big/medium hit SRTs + every-beat SRT + CSV + click-check WAV in `<project>\FX Markers` |

Also used: `vrgdg-h3-start-frames/scripts/frames.py` (H3 Image renderer), `vrgdg-h3-image-ref-video/scripts/`
(`setup_project.py`, `common.py`, `scribe.py`), `vrgdg-h3-film/scripts/gen_music.py` (YuE2 graph).

## Defaults (what the user gets from one line)

| | default |
|---|---|
| cast | the singer (female unless told) + one silent partner when the idea is sensual/romantic; only the singer sings; everyone around 25 unless the user gives an age (then that age, exactly) |
| mood | sexy and sultry, cinematic; kissing and touching OK, no nudity ( when the user says "not suggestive") |
| look | Claude invents an original look per video (genre, era, places) - never a casual outfit or an everyday location; natural, motivated light with visible sources; muted film colour |
| song | YuE2, 2:30-3:00, 3 takes; lyrics by Claude (2 verses + 2 choruses, 4 lines each, sung lines with gaps) |
| images | H3 Image: 3-panel sheets with grey face circles + 1 start frame per scene, backgrounds written in the prompt |
| video | Image + Reference to Video, Singularity v1.3 int8 for every preset; pass 1 at 1280x704, 1.5x learned latent upscale to 1920x1056 for pass 2; the model preset the user picks (section 10a; SR 25/8 if they don't); RTX VSR to 2k; warm-up 5; feedforward only on scenes > 8 s |
| scenes | 6-10.5 s (never > 12), 3 shots on 8-10.5 s, 2 on 5-7 s, one extreme close-up detail shot per scene |
| run | unattended: no questions once it starts; watchers every 15 min (images) / 30 min (video); ComfyUI may be restarted after a crash |
| output | `<Title>_FINAL.mp4` (plain) + `<Title>_FINAL_FX.mp4` (the FX preset FX on copies), 1920x1080, real song mix, REPORT in HANDOFF.md |

**Before the user leaves** (only if they are still there): ask in ONE message only what changes the run - **which model preset** (section 10a, always ask, with
AskUserQuestion), may the watcher restart ComfyUI, how intimate (kissing/touching OK?), does the partner sing, any must-haves. Then never ask
again until it is done. If they say "you choose" or are gone, use the defaults.

**Review mode vs unattended:** if the user is present and asks to review, show start frames and drafts and wait
before finals (, ). Unattended (the THORN AND
HONEY brief): Claude reviews images itself, drafts everything, does NOT review pass 1, finalizes everything, stitches.

## 1. Work folder and brief

- Check `output\` first (). Folders: `output\<Title>\_claude_work` (WORK),
  `output\<Title> frames` (images), Builder project `output\<Title>` (setup may name it `<Title>_002`).
- `WORK/project.json`: `title`, `frames_folder`, `song_style`, `singer`, `seed_base` (e.g. today as 2026MMDD),
  later `song_seed` and `builder_project`.
- `WORK/NOTES.md`: the user's brief (verbatim points), the story (title, logline, beat per section), the places
  (text only), the rules below that apply. `WORK/HANDOFF.md`: where everything is + a status log with 12-hour
  times, updated after every stage, so a new session (or a context summary) can carry on.

## 2. Concept, story, lyrics

- Original story with a clear arc over the song (meeting -> pull -> intimacy -> turning point -> resolution), 4-6
  places that are part of the story, each with its own light. No copying the user's past videos or any real video.
- Lyrics: `WORK/lyrics.txt` with `[verse]` / `[chorus]` headers, every sung line once in order (repeat the chorus
  text in full - no "x2" or "repeat" markers; Forced Alignment needs the exact sung text). Leave gaps: YuE2 sings
  roughly a line every 5 s with ~5 s of music between lines, which gives the detail shots their place.
- Don't act lyrics out literally ().

## 3. Song (YuE2) and stems

```
song.py WORK 120701 120702 120703            (3 takes, ~10 min each, one at a time)
lyric_timing.py take WORK WORK\audio\song_120701.mp3   (for each take)
song.py WORK --pick 120703
stems.py WORK
```
Pick: under 3:00, most lyric words heard, loudness that builds (not flat), a real ending (fade or final hit, not a
cut-off). Record the pick and why in HANDOFF. `audio/render_audio.wav` (song + 3 s; the last scene must end before the audio does or its render fails "extends beyond the available source audio") is the Builder's audio;
`audio/SONG.wav` goes under the final stitch.

## 4. Lyric timing - ALWAYS both passes ()

```
lyric_timing.py full WORK          Scribe the vocal stem -> cues.json (line times) + Forced Alignment -> words_full.json
(after step 8: plan.py run once without LYR so plan.json has the scene times)
lyric_timing.py scenes WORK        per scene: Scribe the slice (check) + Forced Alignment of slice + its words -> scene_align/
```
Audio-only Scribe mishears sung words (including similar-sounding words) and can miss a whole line; Forced
Alignment gets audio AND the words, so its times are the ones used. Scribe can stretch a held last word over the
silence after it (a 5 s "sleep") - trust Forced Alignment / the stem level, not that end time.

## 5. Scenes

Cut scenes in the gaps between sung lines (cues.json), 6-10.5 s, the whole song plus 1.5 s covered, first
scene at 0. Instrumental intro/outro: no singing scenes (partner, places, the singer's silent close-ups). Every
scene names who is in it and which place.

## 6. Character sheets (H3 Image) - 

**Create each look from the song, not from a default.** Build every character from this video's song, story,
places and colours: what kind of person belongs in this world, and what face, colouring, hair, facial hair, build
and wardrobe follow from that. There is no stock man or woman - no go-to "olive skin, dark wavy hair, short
beard" partner. Age: around 25 unless the user gives an age; a user's age is used as given. Before rendering the
sheets, read the HER_LOOK / HIM_LOOK of earlier videos (`output\*\_claude_work\plan_frames.py`) and the
example's; if the new face reads like one of them (same colouring + hair + facial hair), change it.

Fill `HER_LOOK` / `HIM_LOOK` in plan_frames.py (copy of `plan_frames_template.py`): one paragraph naming everything
the video must keep - face, hair, makeup, headpiece, every garment, **rings and nails**, shoes, build. That one text
is repeated word for word in every start frame and every video card; it is how hands, rings and nails stay the same
with no photo of them. Render `frames.py WORK 9101 9102 9103 9201 9202 9203 --no-sound`, read each image, pick one
per character into `WORK/sheets.json` ({"her": file, "him": file}). Reject: no grey circles in panels 2-3, extra or
missing garments, duplicated items (two clasps), wrong hands. Then make every text that mentions a side (clasp at
the left shoulder) match the chosen sheet, or drop the side.

### 6b. Multiple outfits per character

When anyone has more than one outfit, a costume change mid-video, or any "look 1 / look 2" in the brief. Method code
(no looks, outfits or places - all placeholders): `references/multi_outfit_method/multi_outfit_template.py`. Tested on
2 characters x 2 outfits; identity held in every scene. Write every look, outfit and place fresh from the new song.

1. **Face sheet first, one per character, with no outfit in it.**
   - Write `face_sheet()`: a 3-panel extreme close-up of the head (front / 45° / 90° profile) on plain grey, with bare
     shoulders and the face, hair and makeup only. Since nothing in it is hidden, no grey circles.
   - Ids are `91vv` (her) and `92vv` (him). Render 3 versions each, then pick one into sheets.json as `face_her` /
     `face_him`.
   - The face text is one shared base string (`HER_BASE`/`HIM_BASE`: hair, skin, eyes, lips, makeup). Every outfit
     text is that base plus the outfit.
2. **Then one outfit sheet per outfit, built FROM the face sheet.**
   - Write `outfit_sheet()`: the normal grey-circle 3-panel sheet, but Picture 1 is the chosen face sheet: "Picture 1
     is the face reference sheet of <Name> ... Keep exactly this face, skin, eyes, lips, hair and makeup", and
     "<Subject 1>'s face is the face in Picture 1".
   - Ids are `93vv`, `94vv`, … (one hundred-block per character × outfit). Pick into sheets.json as `her1`, `her2`,
     `him1`, `him2`. Example: `{"face_her": ..., "face_him": ..., "her1": ..., "her2": ..., "him1": ..., "him2": ...}`.
   - Hands (nails, rings) live in their own string (`HANDS`), shared by every outfit of that character, unless the
     story changes them.
   - Write each outfit as two texts:
     - The full outfit, for the sheet and the video card: headpiece, every garment, shoes.
     - **An upper-body version** (`U_HER1` …): only what shows from the waist up. Medium/close start frames use it.
       If the frame text names boots, H3 Image frames the shot full-body.
3. **Start frames: `F(n, who, outfit, prompt, ...)`** picks `SHEET[f"her{outfit}"]` / `SHEET[f"him{outfit}"]` as the
   card. Use the face sheet only to make outfit sheets, never as a start-frame ref. Each outfit gets a keep block (`KU1`,
   `KU2`), using the upper-body wardrobe text, plus "Keep every face, hair and outfit exactly as in the pictures".
   - Medium shots: say "framed from the waist up".
   - A same-place reference frame must be in the SAME outfit (or the old outfit bleeds in) and is a location reference only.
4. **Video cards in plan.py: one CARD per character × outfit** (`"her1"`, `"her2"`, `"him1"`, `"him2"`). Each is
   named in the list as "<Name> (<outfit 1 label>)" / "<Name> (<outfit 2 label>)", with the description `NAME, role: BASE + outfit + HANDS`.
   - Each scene's refs list holds only that scene's outfit (`A1 = ["her1", "him1"]`, `A2 = ["her2", "him2"]`).
   - The card sentence still reads "<Picture N> is the character sheet of <Name>", with the name and no outfit label.
5. **The costume change is a hard cut between scenes, on a hit.** Never write the change inside a shot: H3 can't morph
   wardrobe. Put the cut on a big hit or a chorus start (check hit_markers / the drum stem). The FX pass's flash on
   that cut sells it. Tell the user this up front if they asked for an "in-shot transformation".
6. **Order scenes by outfit.** Keep each outfit in one continuous run of scenes, each run with its own places. Going
   back to an old outfit later means re-checking every frame's wardrobe.
7. **Check every frame's wardrobe against the outfit it should have.** Look for the right outfit, no garment from the
   other outfit, and the same rings and nails.

## 7. Start frames (H3 Image), one per scene

Write plan_frames.py `F(...)` per scene: sheet card(s), "{PLACE}{PEOPLE_PART}", the composition (framing, camera
height, who is where in the frame, pose, hands, face direction, expression, lips), the look sentences, keep line,
light block, FILM. Rules that bit in the original-song example:
- **Light:** low-key, every warm light from a visible flame or lamp, fog on the ground only, no glowing haze, no rim
  light on every edge. Too many candles and a bright moon gave a "book cover" look - write "small candle stubs in
  clusters", "black clouded sky", "most of the frame close to black".
- **Faces medium or closer;** wide shots show backs or turned-away faces ().
- **Say exactly what you want:** "held from behind" came back as a front embrace until the frame said "she stands in
  front facing the camera, her back pressed against his chest"; a "neck kiss" became a lip kiss until "his lips
  pressed to her neck... Their mouths are apart."
- **Empty backgrounds:** a lone figure in an empty landscape got a clone of the sheet behind her until the prompt
  said "the moor behind her empty heather and mist all the way to the horizon".
- Lying poses: faces upright or side view (); arms in front of the body
  ().
- **Same place: a start frame is a LOCATION reference only - never edit a start frame** ():
  render the first frame of each place from text; later frames of that place may get it as a location reference (materials,
  plants, light) and nothing more. Never retouch a start frame or re-render a scene from its own earlier frame, and never
  word the reference so H3 Image reproduces it ("keep that place, camera closer" came back overbaked with the same backdrop
  and the people pasted in - a prior test). Name the new camera position concretely and what is behind / in front of
  the people from there. Never make empty location plates.
- **REQUIRED before approving: one grid per place** (): every frame of a place
  side by side; reject any that repeats another frame's backdrop, poses the people front-on before a flat symmetric
  backdrop, or does not show them inside the space.

Run `plan_frames.py`, then `frames.py WORK 101 201 ... --no-sound > frames_r1.log` in the background with
`watcher.py WORK 15 frames_r1.log`. **Review every image** (Read it): head count, clones, extra/backward limbs,
hands and fingers, wardrobe vs sheet, light. Retake by rewording (VER bump = new seed), up to 5 tries per scene, then
keep the best or simplify to a close-up. Compare rounds side by side (ffmpeg hstack) and pick per scene into
`WORK/approved.json` {"n": "sNN0V_00001_.png"}.

## 8. Builder project

`plan.py` (copy of `plan_template.py`) holds the settings above, the cards and the scenes; run it, then
`vrgdg-h3-image-ref-video\scripts\setup_project.py WORK`. Put the real project id into `project.json`
`builder_project` (and plan.py writes it into plan.json). Verify the saved settings in the session file.

## 9. Video prompts - every singing shot carries its lyric line

If the H3 Music Video companion skill is installed, its [music video prompt guide](../vrgdg-h3-music-video/references/music-video-prompt-guide.md) shows how to direct from an approved opening, route stems by shot, and preserve good coverage in a retake.

Per scene in plan.py: `S(n, start, end, refs, extra, shot1, shot2, shot3)`.
- Shot 1: the start frame restated + the action ("Opens exactly on the start frame:" is added). Shots 2-3 begin
  `NEW` ("A new camera angle in the same place, continuing the same moment:") or `DET` (extreme close-up detail:
  hands, rings, fabric, a prop; "focus pulls from ... to ...").
- Cards: `<Picture N> is the character sheet of ...` for every sheet (added by card_lines), "Exactly two people are
  in the video." (). Picture 1 is the start frame.
- **Positive wording only - H3 video prompts have no negatives** (user rule; "never sings", "lips stay closed",
  "no ..." make H3 do the thing). Singing: `SING` = "<Name> sings with passion in full voice, her mouth moving in sync
  with <Audio 1>, her brow tight with feeling." on the shots where she sings. **Never write the mouth opening wide,
  open-mouthed or the jaw moving** - it makes the mouth go too wide and funky; the mouth is only ever "moving in sync
  with <Audio 1>". The silent partner gets `HIMQ` = "<Partner> listens quietly, his expression calm and intent." and
  her non-singing faces `HERQ` = "<Name> listens quietly, her expression calm and soft." - no mouth or lip words for
  silent people at all. Cards say "a silent <role>", never "who never sings". **Claude writes every shot this way
  from the start** - including every prompt fix made overnight - so nothing ever needs catching. As a safety net
  plan.py prints a `WORDING` line for any negative (never/not/no/without...) or mouth-open/jaw wording outside the
  lyric tags, but it never stops: an unattended run must never fail on wording.
- **Lyric lines (LYR):** after `lyric_timing.py scenes`, give each singing scene its shot order, cut times and the
  words per shot. Cuts go in the printed gaps: singing shots hold the words, the detail shot sits in an
  instrumental gap (reorder so it does). plan.py checks the words against scene_align and takes the times from it;
  it refuses a singing shot without a lyric line. Result per shot:
  `The lead singer sings in sync with the vocals in the song from 0.74 s to 3.02 s, <d>[English, sultry, beckoning, singing] Let the <i>lights</i> rise</d>.`
- Wording traps: no slow/breath/steam/wet/sweat/blazing words outside the lyrics, no quote marks, no figurative eye
  words, no fades, positive wording only (no never/not/no/without, no mouth-open or jaw words), describe only what is on screen, the partner's wardrobe change written per
  scene (NOCLOAK-style extras). plan.py prints CHECK WORDS and WORDING lines - fix every one before the queue starts.
- **Read every built prompt in full** (plan.json) before the queue starts ().
  The run must start clean: plan.py runs with no error and prints no CHECK WORDS / WORDING line. After any overnight
  prompt fix, run plan.py once yourself and check the same before leaving the queue alone. If plan.py ever errors
  during the run, runner.py logs "plan.py FAILED" and keeps rendering from the last good plan.json - it never stops.

## 10a. Model presets (ask first, every video)

All presets: Singularity v1.3 int8, pass 1 at **1280x704**, **1.5x** learned latent upscale, pass 2 at 1920x1056.
Defined in `scripts/presets.py` (run it to print the list); put the pick in `project.json` as `"preset"`. plan.py
applies its settings and config.py takes its graph check from it. Ask with AskUserQuestion before the run starts.

| preset | pass 1 | pass 2 |
|---|---|---|
| `ORG 25/8` | 25 steps, Self-Refine off, no LoRAs | turbo 8-step 768p LoRA, 4 steps, denoise 0.30 |
| `SR 25/8` (default) | 25 steps, Self-Refine on, no LoRAs | turbo 8-step 768p LoRA, 4 steps, denoise 0.30 |
| `LCA 50/3` | 50 steps, LiteCa-H3 on, Self-Refine off, no LoRAs | turbo 8-step 768p, 3 steps, denoise 0.25, + LMS 0.60 + Regen 2K 0.70 |
| `AF 4/2` | AnyFlow 4 steps (Builder `anyflow_pass1`), euler, sigma shift 12/3, Self-Refine off | AnyFlow Ref2VA LoRA, 2 steps, denoise 0.30, euler, sigma shift 12/3 |
| `AF+ 4/2` | as AF 4/2 | as AF 4/2 but denoise 0.25, + LMS 0.60 + Regen 2K 0.70 |

"+" on pass 2 always means adding LMS (`minimax_h3_lms_v1.0_r64`) at 0.60 and the regenerate 2K refiner
(`minimax_h3_open_regenerate_2k_refiner_rank_16_bf16`) at 0.70 as pass-2 LoRAs ().
The AF presets use the Builder setting `anyflow_pass1` ("Use AnyFlow on pass 1", if present). ComfyUI must
have been restarted after it was added, or the first draft's graph check writes ABORT (no AnyFlow2Sigmas in the graph).

## 10. Render

```
tasks.txt: "draft 1" ... "draft N", then "finalize 1" ... "finalize N"
approved.txt: the scene numbers allowed to finalize (unattended: all)
runner.py WORK >> runner.log      (background)
watcher.py WORK 30 runner.log done.log   (background; on exit read watcher.log and act, then start it again)
```
Drafts always run before finals; memory is freed before and after every render; draft 3 tries, finalize 4. The
first draft's real graph is checked against the preset's `expect` (model, Self-Refine, LoRAs, LiteCa / AnyFlow nodes,
pass-1 steps, 1280x704). A mismatch writes `ABORT`. Estimate the remaining time from the first finished renders. In review mode share the draft paths and wait for approval. In unattended mode create `STOP` after the queue finishes so the runner exits.

Redo a scene: back up first (: `old versions\vN`), edit plan.py, append
`draft N` (and `finalize N` once approved), restart the runner if it exited.

## 11. Finish

```
fx_stitch.py WORK plain     -> <Title>_FINAL.mp4
fx_stitch.py WORK fx        (the FX preset preset on copies in fx_scenes, ~1.5 min per scene)
fx_stitch.py WORK stitch    -> <Title>_FINAL_FX.mp4
hit_markers.py WORK --bpm N -> output\<builder_project>\FX Markers\   (ALWAYS, automatically, at the end)
```
**CapCut FX markers - always made at the end, without being asked** (the a natural-light example method, so the user
knows where to put FX in CapCut). `--bpm` = the tempo in the song's style text. It writes `<Title>_HITS.srt` (big +
medium hits, labelled with size, stems, FX idea "flash + shake" / "zoom bump", scene or "on the cut into scene N",
and "CHORUS 1 STARTS" etc.), `<Title>_BIG_HITS.srt`, `<Title>_BEATS.srt` ("BAR n · 1", "· 2" ...), `<Title>_HITS.csv`
and `<Title>_hits_click_check.wav` (the song with a click per hit: high = big, low = medium). Check the printout:
the tempo must match the style's BPM (it halves a double-time track itself), the beat grid must start near the first
note, and a chorus start should land on a "BAR n · 1". Hits come from drums/bass/other (never vocals); where there are
no drums (quiet intro or verse) bass notes count as hits, so a near-silent opening simply has no hits. More or fewer:
`--big N --medium N` (defaults: length/6.5 and length/2.7). In CapCut the SRT is imported as captions; its blocks sit
on the hits; the FX go there and the captions are deleted after.
Then touch WATCH_DONE, write the REPORT section in HANDOFF.md (song seed, picks, retakes, anything kept that is
not perfect, both file paths and the FX Markers folder, length vs song) and open the plain video for the user ().
Save a short project memory (folder, choices, lessons) like the other music-video memories.
