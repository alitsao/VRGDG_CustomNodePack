# Band music video production notes

## 1. Performance and story

Alternate the band in a home location with the singer's journey through a few other locations. Use choruses and instrumental breaks for the ensemble. A recurring foil can connect the solo scenes and pay off in the final performance.

## 2. Example render settings

- Reference-to-video, **2 Pass**, standard pipeline, no DMAD.
- Model `Minimax-h3_Singularity_ref2va_v2_int8`; pass 1: 25 steps, res_multistep / simple, denoise 1.
- Pass 2: LoRA `minimax_h3_ref2v_turbo_8step_v1.1_768p_comfyui_bf16` at 1.0, 4 steps, denoise 0.30.
- Resolution 2k. **No latent continuation.** Scenes 2-8 s. Feedforward only for scenes over 8 s (none were).
- `ref_image_size` max; a scene with **6 or more pictures** renders at `match` (the Builder now does this itself).
- Every scene runs both passes (draft, then finalize from the saved latent). Drafts are **not** reviewed in an
  unattended run.
- Out of memory: clear RAM/VRAM, retry 3 times, then `ref_image_size: match` for that scene (night_run.py).
- Check availability with `check_inputs.py` if the brief specifies a model or LoRA.
- `config_example.json` holds all of it.

## 3. Audio and word timing

- **Key or no key.** If the user gives an ElevenLabs key, test it first (`elevenlabs.py --work W test`). Use
  Scribe on the lead-vocal stem (`elevenlabs.py stt`). If there is no key, or it is rejected, use the Video
  Builder: `builder_transcribe.py` splits stems with the Builder's Demucs (`POST audio/stems`) when the user gave
  none, then times the lyrics with the Builder's Stable-ts / Whisper large-v3 (`POST lyrics/align`), and saves the
  words in Scribe's format. `align_lyrics.py` then works the same either way. Never stop the video because a key is
  missing.
- **Time on the lead-vocal stem, not the mix.** The user's own stems are cleaner than a Demucs split; use them when
  given (`lead_stem_path`).
- **Check the ending manually.** Compare the last lines and every held note against `vocal_activity.py <lead stem> --detail A B`. Correct errors in `lyrics_timed.json`.
- **Use stems to decide who plays.** Feature each instrument and backing vocal where its stem is active.
- **Vocal-free audio** for every scene where the singer is not on screen or not singing (intro, instrumental
  breaks, band-only shots), so no face lip-syncs a voice that is not theirs. `build_track.py` writes
  `full_track_no_vocals.wav`; with the user's stems, mix every stem except the lead vocal (pad 1 s).
- **A spoken bridge** is cued as speech (`say()` in the spec: "speaks in sync with the voice in <Audio 1>",
  `[English, deadpan, speaking]`), not singing.

## 4. Reference pictures (Krea 2 two-pass, through the API)

- Route: `POST /projects/{pid}/references/{subjects|locations}/{id}/image/generate` with `prompt` and
  `settings: {seed, seed_mode: "fixed"}`. The job result has `saved_path`. `make_refs.py gen ID SEED...` does it
  and copies each candidate to `refs/`; `make_refs.py pick ID SEED` puts the chosen one on the card.
- Generate **2-3 seeds per card** and pick. Use seeds far apart (211, 212, 221, 231...).
- **Three-panel sheet wording that works** (in make_refs.py `SHEET`): "one single continuous image ... the same
  person three times, side by side ... On the left third: an extreme close-up of the face only ... In the middle
  third: an upper-body view ... On the right third: a full-body view from head to shoes ... no borders, no frames,
  no dividing lines and no text." The older "LEFT PHOTO / CENTER PHOTO / RIGHT PHOTO" wording drew thin divider
  lines between the panels.
- **Krea ages people.** "In his mid-20s" gave a guitarist of about 40. "A handsome young man of 24 with a fresh,
  smooth youthful face and bright eyes" and "a beautiful young woman of 25 with a soft heart-shaped face" worked.
  The first singer came out hard-faced until "soft heart-shaped face, full cheeks, big eyes, delicate features"
  was added.
- **Spell out the genre look item by item.** "Punk drummer" alone gave a plain man; naming the buzz cut, braces,
  splattered jeans and oxblood boots gave a punk.
- **Empty hands on the sheet**, plain garments (no logos, so no fake text), solid mid-grey backdrop.
- **Review every character sheet and replacement.** Check the three framings, the continuity of the face, hair and outfit, the blank backdrop, and empty hands.
- **Locations:** "A clear cinematic environment reference photograph of ... Wide eye-level framing that shows the
  layout of the whole space, photorealistic, empty and still, a place with nobody in it." Name every feature a
  scene will use (the stamp rack, the turnstiles, the button panel). The band's location needs **a wide open floor
  area** for the band.
- **Use a fixed stage map.** For a raised platform, describe the band standing on its boards and the open floor below it.
- When the user supplies the pictures instead: never crop or edit them; build cards with `setup_refs.py`
  (`refs.json`). If a sheet leaks an instrument or a second outfit, show the user and ask for a fixed sheet.

## 5. Idea and scene plan

- Give the singer one visible action per story scene. Use a moving camera where it helps the action read, and give supporting characters specific reactions.
- **Lyrics set the mood, not the action.** Don't act lyrics out literally.
- **Use every location**, spread across the song; return to the band for every chorus.
- **Scene lengths 2-8 s, cut in vocal gaps, never mid-word** (`setup_timeline.py --dry-run` flags boundaries that
  cut a word). Most scenes are two shots: the second starts where the first sung phrase ends.
- **An ending that plays through:** the last scene lands the final hit with everyone still playing.
- Write the plan into `timeline.json` (start, end, label) and the idea + band map into the spec's docstring.

## 6. Prompt rules that fixed real failures

| Failure | Fix (wording) |
|---|---|
| Two strangers with guitars behind the singer | **Every band member's card is in the cast of every band scene**, even when they are only in the background. A missing card makes H3 invent a stranger. |
| Two guitarists / a cloned bandmate | A single-member shot says "**exactly one person in the frame, {guitarist} alone**". |
| Two drummers | "**{drummer}, the band's only drummer**" every time; the stage map says "**exactly one drum kit, one drummer, one guitarist, one bassist and one singer**"; wide shots add "exactly four people on the stage and one drum kit". |
| Only some members on the stage; band beside the platform | A fixed **stage map** with each member's spot; every wide shot names "all four band members in view at their own spots"; for a raised stage use the ON_PLAT wording (section 4). |
| Long static wide shots | **Start wide and move in at once** (push-in, orbit, arc, fast glide), or cut to a medium/close shot. Opening a scene on a medium shot is fine too. |
| Huge microphone head | Mic wording "**a standard all-black handheld vocal microphone**", later "**the same all-black handheld microphone**". **No grille / mesh / head words**: "with a black metal mesh grille" made the head huge. Microphone only in band-location scenes (`stage` variant); the lint forbids mics and instruments anywhere else. |
| Band lifts arms and stops before the last note ends | The last hit **keeps playing through**: "the band lands the final crashing hit together and keeps playing through it ... all four hold their places with their instruments still sounding as the last chord rings out". |
| Streaky lines on her face | No rain, wet or streak words near a face (a "rain-streaked window" behind her put streaks on her skin). Also never "tears/torn" (wet-word lint): write "rips/ripped". |
| Bug-eyed face | Never "eyes flashing wide"; use "sharp steady eyes", "one brow lifting". |
| The stamp changed shape and never left his hand | **Prop gags as separate visible steps**: "presses the rubber stamp down onto the back of his hand for one beat, then lifts the stamp up and away out of the frame, and a round red ink mark is left". Name the prop the same way each time ("the wooden-handled rubber stamp"). |
| The drawer slid along with her | Fixed furniture stays fixed: if she walks, she does not pull a drawer at the same time. Write "she stops at the cabinet, pulls the drawer open, then walks on". |
| She grabbed his face instead of two pats | Touch gestures on another face come out bigger than written; keep them light ("taps his cheek once with two fingers") or leave them out. Exits written at the end of a shot often don't happen; put the exit early in the shot, or end the scene on her in frame. |
| Singer left at the bottom of the frame as the camera rose | Pair any crane-up with the framing: "the camera rises while keeping her framed from the waist up in the centre". |
| Choppy repeated frames that follow a shot, not a seed | See section 8. |

Prompt rules for band scenes
- **Positive-only wording**, no negatives. Describe only what is in view.
- **No style, lighting or blanket camera boilerplate.** The references carry the look. One facial-acting sentence
  per scene type (the spec's `STYLE`, `STYLE_RUN`, `STYLE_BIG`, `STYLE_BAND`).
- **State the first frame**: "The first frame is already a medium close-up at her eye level: ...".
- **Continuity across cuts**: open with `CONT_OPEN` ("All shots are one continuous performance: every person keeps
  their exact position ..."), and start each later shot with `C` ("continuing directly from the previous shot's
  final moment, ...") plus where people still are.
- **Lyric cues** from the word times, never quoted: `cue(n, a, b, emotions, text)` builds
  `{sung} from 0.00 s to 6.40 s, <d>[English, low, hushed, dangerous, singing] Follow the <i>rhythm</i> home</d>`.
  Two or three emotion words, `<i>` on stressed words.
- **Silent people**: "lips pressed together" for every bandmate in every shot (`LIPS3`), and for the foil
  (`CLERK_QUIET`). The singer has closed lips in shots with no sung words.
- **Players play in time with their stem**: "slashes clipped chords on his white electric guitar in time with the
  guitar in <Audio 1>". Mistimed fingers are normal for H3; don't re-roll for them.
- **Medium and close shots while she sings**; never wider than full body for the singer.
- **Read every built prompt top to bottom before rendering.** Shared constants carry bugs into every scene (the
  mic grille wording did).
- Prompt length under the lint's 7000 characters: shorten character descriptions, not the action.

## 7. Rendering unattended

- `night_run.py --work W parent <scenes in order>` started with the Bash tool's `run_in_background` (never a bare
  `&`), then a Monitor on `logs/night.log`. It drafts and finalizes each scene, clears memory before and after
  every render, retries out-of-memory errors, re-rolls a choppy take once, and stitches at the end.
- `--recover` uses the configured launcher to restart ComfyUI when it stops answering. Use it when the user has approved recovery. The runner otherwise waits for ComfyUI.
- After a PC restart ComfyUI may not be running. Ask the user to start it, or with their permission start it
  with their launcher, before the run.
- Render order: scenes that test the hardest things first (a full-band wide, a single-member shot, a gag with a
  prop), then the rest in timeline order.
- Retakes while it runs: append scene numbers to `logs/extra_jobs.txt`. Forced retakes later:
  `night_run.py --work W retake 5 6` (copy the current take to `takes/keep/` first).
- Keep every old take before re-rendering (`takes/keep/sceneNN_<why>.mp4`).

## 8. Repeated frames and RIFE

- Singularity V2 pass 1 sometimes repeats every 2nd or 4th frame. It reads
  as choppy motion and is invisible on still sheets. `held_frames.py` counts them: 0-6 clean, 7-11 mild, 12+
  choppy.
- night_run.py re-rolls a take with 12+ once and keeps the smoother of the two.
- If choppiness persists across seeds, try repairing an otherwise good take with `rife_fix.py IN.mp4 OUT.mp4`. It keeps alternating frames, interpolates back to 24 fps with `FL_RIFE`, restores the real frame at each hard cut, and copies the audio. Check frame count and sync before selecting the repaired take and stitching again.

## 9. Review

- Review **every finished take at zoom**. Count the people and
  drum kits in every band shot; check the mic size, everyone at their spot (and on the platform), who is singing,
  the foil's lips closed, the first frames, and the last frames of each scene against the next scene's first
  (`cut_sheet.py`).
- `held_frames.py` on every take.
- Compare the prompt and frame sheets for each finished scene. Record issues by scene and recheck any replacement takes.
- Unattended: re-roll clear failures (wrong head count, strangers, a broken gag) within the budget, then put the
  rest on the watch list. With the user present: list the issues, propose fixes and **wait for their OK**.

## 10. Delivery

- `stitch.py --work W --prefix TITLE`. The checks must show duration = song, 0 ms sync in every scene, no black
  or frozen stretches, and no fade-in at the start.
- **Never overwrite a film**: number new stitches `_2`, `_3`, ... and keep the first stitch (`_auto`).
- `REPORT.md` (assets/report_template.md): the final's path and length, the settings, what happened overnight,
  a retake table, the watch list worst first, what is clean across the film, how to change a scene.
- `HANDOFF.md` written before the run starts, so another session (or Opus) can take over.

## 11. Diagnosing retakes

Confirm the issue against the exact take used in the edit. Check blocking and head count, microphone proportions, the final playing beat, face artifacts, and frame cadence before choosing a new prompt, seed, or interpolation repair.

## 12. Do-not list

- Don't edit `vrgdg_builder_session.json`; only the API writes project files.
- Don't change, load or unload the LM Studio model (this workflow doesn't need the LLM at all).
- Don't print or log the ElevenLabs key. Don't send the user's name, email or files to outside services (beyond the
  ElevenLabs transcription they asked for).
- Don't crop or edit the user's reference pictures.
- Don't queue renders the user didn't ask for; one GPU job at a time.
- Don't review drafts in an unattended run, and don't wait for an answer when the user is away.
- Don't re-roll a scene more than the budget; don't reword a scene the user accepted.
- Don't fade the film in from black at the start.
- Don't describe the mic's grille or head; don't write rain, wet, tears or torn near faces; don't write "eyes
  flashing wide".
- Don't leave a band member's card out of a band scene; don't let a wide shot stay wide.
- Don't make a fixed object move with a walking person.
- Don't trust small review frames: zoom and count.
