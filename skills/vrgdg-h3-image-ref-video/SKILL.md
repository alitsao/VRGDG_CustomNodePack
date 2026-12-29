---
name: vrgdg-h3-image-ref-video
description: Make a music video in the VRGDG Video Builder with MiniMax H3 "Image + Reference to Video" - every scene starts on a start frame made with H3 Image (the new H3 image edit) from the user's character sheet(s) plus a location picture or a prompted background, and the video keeps the character sheet as subject reference for identity; 8-10 s scenes with 3 camera shots each, lyric cues from ElevenLabs Scribe on the vocal stem, all start images first for the user's review, then queued pass-1 drafts, the user's review (or an optional Codex review file), and pass 2 with feedforward on long scenes. Use it whenever the user gives Claude a folder with character reference images, a song (and vocal stem), lyrics and notes and wants images and video prompts made, start frames to review, drafts queued or finals rendered "the image + ref to video way" or "like the image-reference example" - including high-fashion, model-pose, singing-and-dancing performance videos - even if they only give a folder path.
---

# H3 Image + Reference to Video music video

The user gives a folder. Claude plans the video, writes every H3 Image prompt and every multi-shot H3 video prompt,
makes all start images for review, then renders drafts and finals through the Builder's Agent API.

## 0. Precedence and efficiency

- **The user's notes in the folder override every rule in this skill.** Read every text/markdown file in the folder
  first (rules, style, plan, beat sheets, model settings). Where a note and this file disagree, follow the note, and
  say in one line which rule you overrode. If two notes disagree with each other, ask.
- The user is usage-limited. Don't re-read big files, don't view images or videos unless asked or a check needs it,
  send long mechanical work to background scripts, and keep replies short. They review images and videos themselves;
  an optional Codex review file may stand in for them (section 7).
- Follow `vrgdg-builder-api` ground rules: never start/stop ComfyUI or change the LLM; one GPU job at a time; never
  queue behind a render that isn't yours. Use the transport helper through `scripts/common.py` (it calls
  `vrgdg-builder-api/scripts/vb.py` with `MSYS_NO_PATHCONV=1` and URL-quoted project names - Git Bash otherwise
  mangles `/paths`, and spaces in names break urllib).
- Work folder: `<user folder>\_claude_work\` holds `plan.json`, `cues.json`, logs. Run scripts with the portable
  Python: `..\..\..\python_embeded\python.exe <skill>\scripts\X.py` from the pack folder (the scripts set cwd).

## 1. Read the folder

Expect: character sheet(s) (often a 3-panel front sheet = face close-up + body, and a face-angles triptych), a
`Locations` folder (optional - otherwise Claude prompts the backgrounds), the song, a stems folder with the **lead
vocal stem**, `lyrics.txt`, style text, and notes/settings files. List what's there, what's missing, and anything
contradictory; ask only what blocks you (e.g. two settings files disagree).

## 2. Timing - ElevenLabs Scribe on the vocal stem

```
scripts\scribe.py WORK "<vocal stem>" "<lyrics.txt>"          # requires ELEVENLABS_API_KEY or --key
scripts\plan_cuts.py WORK <song seconds> [--min 8 --max 10]
```
`scribe.py` uploads the stem (MP3) to Scribe v2 with word timestamps and aligns lyric lines -> `cues.json`
(full-song seconds; unmatched lines are listed - fix by hand). `plan_cuts.py` cuts **8-10 s scenes** (user's
default) in the middle of gaps between sung lines -> `plan.json` scenes with scene-relative cues. Read the printout:
move a cut if it splits a sentence badly or leaves a stub < 6 s. If the user's notes already give scene timings,
use theirs instead. Keep scenes <= ~10.5 s (pass 2 OOM risk grows; feedforward helps but don't push past 12).

## 3. Plan and project

Fill `plan.json`: `project` (= song title), `song`, `settings` (only overrides of the user's notes - defaults in
`setup_project.py` are their tested set: I+R2V, 2 Pass, 2K, Singularity ref2va model, pass 1 0.5 MP 25 steps
res_multistep/simple, pass 2 1.5 MP 3 steps 0.20 + open_regenerate 2k refiner LoRA, warm-up/cool-down 5,
continuity off), `subjects` [{id,name,description,image}], `locations` [{id,name,image}], and per scene `location`.
Then `scripts\setup_project.py WORK`. It creates the project, attaches the song, lays the timeline with lyrics,
makes the cards, maps them, sets **video references to the character only** (the location is already in the start
frame) and sets **cut frequency 2** per scene (3 shots on 9-10 s, 2 shots on 6-8 s; an 8 s scene needs
frequency 3 for 3 shots; 0 = one continuous take). Set `cut_frequency` per scene in the plan when the default
gives the wrong count, and check `shots_used` from the assemble call matches your shot list.

Location choice: vary across the song; follow the notes' mapping if given. Back-to-back scenes may share a location
now that nothing depends on the previous last frame.

## 4. Start images - H3 Image (write, then generate all, then user reviews)

Settings are the Builder's H3 Image preset: `minimax_h3_image_pruned_int8_convrot`, qwen3vl 32B int8 encoder,
`minimax_h3_image_vae_fp16`, 4 steps, CFG 1, lcm/simple, 5472x3072 -> 1920x1080, LoRAs
`dmad_minimax_h3_4step_full_critic` 1.0 + `MiniMaxH3_Enhancer...epoch_10` 1.0. Fixed seed per scene, recorded.

Per scene set `image_refs` (ordered): character sheet(s) first, then the location picture (omit it when the prompt
invents the background). Write `image_prompt`:
1. "Picture 1 is ... Picture 2 is ..." - say what each picture is (front face + body sheet; face-angle triptych;
   location). Identity line: hair, face, makeup, wardrobe from the sheet - **but only the parts visible in this
   shot's crop** (see rule A). "Keep ... exactly as in Picture 1. She is the only person in the image."
2. Camera and composition first, concretely: height, angle, lens feel, crop (knees-up / waist-up / chest-up /
   close-up), where she sits in the frame, foreground layer, negative space, tilt.
3. Pose and expression (lips parted mid-song in sung scenes), then light, then the style sentence from the user's
   notes (default: "Creative editorial photography with unconventional, imperfect composition, spontaneous framing,
   asymmetrical subject placement and intentional cropping; believable perspective, tactile skin and fabric").

Generate in the background: `scripts\images.py WORK all > WORK\images.log` - tell the user the folder
(`output\<project>\scene_image_previews\scene_NNNN\`, newest file per folder) and wait for their review. Redo only
the scenes they name (new seed for clones/extra people). **No video until the user says go.**

### Image rules learned the hard way
- **A. Never mention anything outside the framing** - not in the pose, not in the outfit list. A knees-up shot that
  said "one boot planted forward" (and listed ankle boots) got a floating boot glued to a broken leg. Match the
  wardrobe list to the crop; pose with hips/shoulders/arms/head; if feet matter, make it full body. (Also true in
  video prompts.)
- **B. Medium or closer.** Wide/far shots give blurry faces in H3. Main character never smaller than full body,
  usually waist-up or closer.
- **C. Vary the camera angle across scenes.** Rotate: low
  angle through foreground flowers/grass, high angle looking down, over-the-shoulder, through a fence gap / glass,
  tight profile, Dutch tilt, backlit flare, extreme close-up with intentional crop. For fashion/model videos: bold
  sculptural poses (contrapposto, hands on hips, arm over head, twisted torso, lying/lounging overhead shots,
  mid-spin dance with flying hair/fabric), dramatic sets and hard light.
- **D. Clones.** If a second copy of her appears, say "She is the only person in the scene" and change the seed.
- **E. Expressions:** "guarded"/"knitted brows" read as pain - write calm, soft, specific expressions.
- **F. If you ever must make a new angle of the same moment** (only when the user asks for continuity from a last
  frame): give H3 Image `[last frame, character sheet]` with NO location picture, describe the resulting view
  concretely (where the photographer stands, what fills the background, which frame edge her nose points to), keep
  her world position and facing direction; if she faced the lens, the new angle is a side profile, never a reverse
  that spins her around. "Move the camera 70 degrees" wording fails. Multi-shot scenes made this unnecessary.

## 5. Video prompts - 3 shots per scene

If the H3 Music Video companion skill is installed, its [music video prompt guide](../vrgdg-h3-music-video/references/music-video-prompt-guide.md) has a worked Image to Video + Ref Images prompt and production notes on using extra shot guides.

Write `shots` (list of strings, one per shot). The Builder adds ONLY `[Shot n] At 00:0x.xxx` and "The shot begins
exactly from <Picture 1>." It adds **no subject or picture line** - sending the sheet in the reference list is not
enough, H3 must be told in words that the sheet is the character (the user's rule; the FX preset went out without
it and that was wrong). I+R2V picture order: <Picture 1> = start frame, then the scene's mapped references in order
(check `GET scenes/N/minimax-references`), so one character sheet = <Picture 2>. Cuts fall evenly (duration/3).
- **Shot 1 starts with the character line:** "<Picture 2> is the character sheet of <name>, the only person in the
  video: <hair, face, makeup, wardrobe from the sheet>. Keep her face, hair and outfit exactly as in <Picture 2>."
  (Each extra sheet gets its own "<Picture N> is ..." line.) Then "Opens exactly on the start frame:" + restate the
  frame's camera, place and pose, then the action.
- Shots 2-3: "A new camera angle in the same place, continuing the same moment: " + tie back to the sheet ("the
  woman from <Picture 2>", or "the legs of the ballerina from <Picture 2>" on a detail shot) + a clearly different
  angle and framing (front close-up / side profile / low or high angle), medium or closer, then action.
- **Before every render read the assembled prompt** and check every picture is named and the character is tied to
  its sheet's tag. `render.py` refuses a scene whose shot 1 has no "<Picture 2>".
- **Singing - ALWAYS:** every singing shot gets its own lyric line, timed per
  scene with ElevenLabs **Forced Alignment**. Send the scene's vocal-stem slice plus the lyric words of that scene to
  `POST /v1/forced-alignment` (multipart `file` + `text`). Audio-only Scribe mishears lyrics and can miss lines.
  End each singing shot with `She sings in sync with the vocals in the song from X s to Y s, <d>[English, emo1, emo2,
  singing] the words, <i>stress</i></d>.` Times are scene-relative, the words use the official spelling, and the line
  has no quote marks and no `<breath>`. Put the cuts on the lyrics, not evenly. Singing shots hold the words; detail
  and closed-mouth shots sit in the gaps ("her mouth stays relaxed and closed"). 
  `_claude_work/scene_align.py`, with `LYR` in `plan.py`. A take the user likes keeps its shot wording; only add the
  lyric lines. Handheld camera wording: gentle sway, small reframe, focus breath.
- Describe only what's on screen (rule A); no style/lighting boilerplate beyond one light line; positive wording.

## 6. Drafts, then finals

User says go -> `scripts\render.py WORK draft all` in the background (approves each scene's image, saves the
assembled prompt, renders pass 1, one retry). Use `render.log` to report which drafts are finished and which scene is rendering.

After approval: `scripts\render.py WORK finalize all` (pass 2 from the draft latent; feedforward on for scenes
> 8 s, off for the rest, off again at the end). A re-rolled scene: edit its shots (prompt), `draft N`, then
`finalize N`. Never change the seed to fix content - change wording. Stitch: `POST /stitch` with
`output_prefix: "<Title>_FINAL"`; report path and length vs the song.

## 7. Review loop

**Default: the user reviews manually.** After drafts, wait for their notes; fix the scenes they name (prompt edit,
`draft N`), and run `finalize` only when they approve (or tell you to run it unattended).

**Optional Codex review (only when present).** Sometimes the user runs a Codex watcher to save their usage. Check
for `output\<project>\draft review.txt` (`N: issue` lines) or `CODEX_START_IMAGE_REVIEW.txt` /
`CODEX_VIDEO_REVIEW.txt` (LOOKS GOOD / NEEDS FIX / REVIEWING). **No such file = manual review; never wait on it.**
If the file exists, after each batch fix each flagged scene and re-draft until clean, then finalize. Only when the
user has said to keep going unattended: if Codex writes nothing within ~20 minutes of the batch ending, run pass 2
anyway - the user asks for redos in the morning. Codex notes on images can ping-pong on tiny details; after two rounds on the same
scene, give the user the choice. Report flagged artifacts honestly (glitch patches, striped overlays: reword the
shot's foreground/motion and re-draft).

## 8. Report

At the end: final path + length, scenes re-rolled and why, anything left to check. Save lasting new lessons to
memory (one fact per file) rather than this skill unless the user asks to update the skill.
