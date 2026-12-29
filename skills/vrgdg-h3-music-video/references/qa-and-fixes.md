# Reviewing takes and fixing them

## 0. Two ways to run (the user picks)

**Review mode** (the user is here and wants to check takes; the storyboard narrative example's fix rounds):
1. **Draft** (pass 1, `render_guarded.py --phase draft`). About 6–10 minutes; every attempt's prompt saved as
   `prompts/scene_NN_dK.txt`.
2. **Review the QA sheet with the user** before proceeding. If they step out and say keep going, queue more drafts back to back
   (`drive_queue.py --phase draft`); still nothing is finalized.
3. **Finalize only approved drafts** (`--phase finalize`), the scene's latest draft (builder-api.md quirk 11).
4. Side renders in a copy (a single shot to splice, an I2V clip, an extra scene) follow the same loop.

**Unattended mode** (overnight, "run them all", "don't stop and don't ask"; the storyboard narrative example's overnight runs):
1. **No draft reviews.** `drive_queue.py --phase both` drafts and finalizes each scene before the next, with memory
   clearing and the out-of-memory ladder. Start it with run_in_background.
2. **When it ends, review every finished take yourself,** write the problem list, and queue one re-roll queue for
   the clear failures within the budget the user set (`--phase both` again).
3. **Stitch the final** and leave `logs/review_*.md` for the morning: what you re-rolled, what you kept, what's on
   the watch list.
4. Never wait on a reply; the GPU must never sit idle until the morning.

**In both modes:** after a user note, propose the fix and wait for their OK unless they told you to go ahead; act
only on problems they confirmed. **When they say "stop", stop the render at once** (kill the queue process, clear
ComfyUI's queue, interrupt) and start over with the fix.

## 1. Review every take, as it lands

- **The QA sheet:** render_queue.py writes `qa/scene_NN_<tag>.jpg` after each take, with 4 frames from the first
  second, 7 across the clip and the last frame. Open it with the Read tool every time.
- **For lip-sync or fast action,** pull a denser strip:
  `ffmpeg -ss 4.0 -t 1.2 -i <video> -vf "fps=10,scale=320:-2,tile=6x2" -frames:v 1 strip.jpg`.
- **Zoom on a face** when a speaker's mouth matters:
  `-vf "fps=5,crop=iw*0.5:ih*0.55:iw*0.3:ih*0.05,scale=360:-2,tile=4x2"`.

**Check in this order:**
1. **Wrong objects:** instruments or a mic off stage, props in the wrong scene, a second copy of a prop.
2. **People:** the right cast, nobody extra from the location image, no clones of the main cast in the crowd, and
   text-only extras looking the same as in their other scenes.
3. **Singing:** her face is big while she sings, the mouth moves on the right person, nothing covers her mouth, and
   no drink in her mouth.
4. **Acting:** strong, readable expressions on every face, and anger that reads as anger.
5. **Framing:** the singer never wider than full body, and no up-skirt or underneath angles.
6. **The first second:** no flash of another shot, and no lens stare. A short look at the camera is fine in a comedy.
7. **The end:** a clean final state, ready for the next cut.

Log a one-line verdict per take in `logs/review.txt` (ACCEPTED or REROLL plus the reason) and tell the user in one or
two sentences.

## 2. Re-roll rules

- **The seed is fixed,** so the same prompt renders the same take. **A re-roll needs a prompt change:** framing,
  action, blocking, or acting.
- **Budget: the user sets it per run** (the party performance example: at most 2 re-rolls per scene; the example overnight: at most 1). Then keep the best of the 3
  takes and put the scene on `logs/watch_list.txt` with what's wrong and where the other takes are. The user redoes
  watch-list scenes themselves later.
- **Back up every take before it's replaced:** render_queue.py copies it to `takes/<project>/video_NNNN_takeK.mp4`.
  To switch takes, `POST /projects/{pid}/scenes/{n}/video/select {"source_path"}`, or use the Builder.
- **Fix the prompt for scenes not yet rendered too:** when one take reveals a wording problem, fix every other scene
  that uses that wording before it renders.
- **Log every re-roll** with its reason in `logs/reroll_list.txt`. The social kit and the report quote it.
- **Small flaws that aren't worth a re-roll:**
  - soft background lookalikes;
  - a brief hand gesture;
  - a stylistic drift in a no-cast scene;
  - a short glance at the lens in a comedy.
  
  Note them on the watch list and move on.

## 3. Common failures and fixes

| Symptom | Fix |
|---|---|
| Instruments appear offstage | Use clean character sheets offstage and introduce instruments in the stage prompt. |
| Duplicate bandmate or bystander | Describe only the visible cast. Give each player a fixed position and specify the instrument count in wide shots. |
| Prop is duplicated | Use the character reference without that prop and introduce the prop separately in the prompt. |
| A silent character mouths the song | Give them a closed-mouth direction and render the relevant passage against vocal-gated audio. |
| The singer's face reads too small | Reframe the sung shot close enough to read the mouth and eyes. |
| A camera cut restarts the action | Carry the outgoing pose into the first shot. When appropriate, use [masked continuation](continuation-alternates.md) in a duplicate and splice only the required frames. |
| The subject keeps looking into the lens | Name a visible gaze target and try a profile or over-the-shoulder opening. |
| A prop action repeatedly lands wrong | Break the action into clear physical steps. Use a storyboard reference when text is unreliable. |
| The scene looks choppy | Inspect repeated frames and try the held-frame repair where available. |

## 4. Across cuts

- **Cut sheets:** after the batch, `cut_sheet.py` puts the end of scene N beside the start of N+1. Check positions,
  props (who has the sunglasses), wardrobe, who is present, and the extras' looks.
- **Same-room runs** (kitchen 5–9, rooftop 26–28) are the candidates for continuation alternates
  (continuation-alternates.md).

- **Compare the last frame of scene N with the first of N+1** for scenes that should flow (the example 5 → 6: she threw the
  glass at the end of 5, and 6 opened with her throwing it again). Fix with masked continuation
  (continuation-alternates.md).

## 4b. Edits after the stitch (splice_scene.py)

- **Swap a scene** for an edited clip (a user's hand edit, a spliced shot): `splice_scene.py --work W --film
  FINAL.mp4 --out FINAL_v2.mp4 23=edited.mp4`. Frame-exact, film audio copied, a PSNR check per swap.
- **Append an ending after the song:** `--append ending.mp4` (the audio is padded with silence).
- **Never use the stitch route's `overlays` for this:** each insert adds a frame and desyncs the rest
  (builder-api.md quirk 13). Rename such files `_OUT_OF_SYNC` so nobody uses them.
- **Splice shots inside a scene** with ffmpeg trim/concat at the hard-cut frame (find cuts with
  `select='gt(scene,0.2)',showinfo`), keep the scene's own audio, and check the frame count and audio checksum.
- **Speed up a slow clip** to fit a shot: `setpts=PTS*<slot frames>/<clip frames>,fps=24`, then `-frames:v <slot>`.
- **Mirror a shot** with `hflip` on its frame range only, when the user asks.

## 5. Delivery checks (stitch.py)

- **Duration:** within 0.1 s of the project audio. The Builder's stitch is frame-accurate: 172.25 s, 4134 frames at
  24 fps for a 172.24 s track.
- **Black and frozen stretches:** ffmpeg blackdetect and freezedetect. Expect none.
- **Frame 0 is a real picture.** Never fade the film in from black at the start, unless the user asks.
- **Overview sheet:** one frame every 4 s. Read it to see the whole video at a glance.
- **sync_check.py:** every scene 0 ms. Over 40 ms or a match under 0.35 means a clip's audio is wrong.

## 6. Report and watch list

At the end, write `_claude_work/REPORT.md` (assets/report_template.md):
- the final's path and length, and the checks that passed;
- the re-rolls and their reasons;
- the watch list, worst first;
- the alternates;
- where everything is;
- any API problems found, offered as fixes for the user to approve.

Keep `_claude_work/HANDOFF.md` (assets/handoff_template.md) current during long runs, so work can continue after a
context reset.
