# Latent continuation: joining scenes into one take

## A. Fixing a bad join in the main project

Two ways, both with Latent Continuation Masked (builder-api.md quirk 14). Pick by what's already approved.

**1. The next scene isn't approved yet**: continue the whole scene.
- Finalize the predecessor first (pass 2 needs its pass-2 latent).
- `set_h3.py --work W 2 continuity_mode=latent_continuation_masked latent_context_frames=39
  continuity_prompt_from_last_frame=false`, then rewrite shot 1 to carry on the predecessor's last frame ("Continuing
  directly from the previous scene's final moment, the same shot, place and poses: ..."). Warm-up frames are 0
  automatically.
- Draft, review and finalize. Review the remainder of the scene as a new take.

**2. The next scene is approved and only its first shot needs a fix**
- Preserve the approved later shots and render a replacement opening.
- In a **project copy**, give the scene ONE continuous shot that continues the predecessor
  (no storyboard card, one shot, the pose from the
  predecessor's last frame, then a small calm action). Render it there (in review mode, draft first for the user).
- Cut its first N frames (N = the old shot 1's length up to its hard cut) and splice them over shot
  1 of the approved take: ffmpeg trim/concat, the approved take's audio, same frame count. Check both joins.
- Drop the spliced scene into the film with `splice_scene.py`.

# Continuation alternates (optional, after the main video is finished)

Use masked continuation to carry movement between scenes. Keep alternates in a project copy so the approved cut remains available.

## Rules

- **Only after the main video is stitched and checked.**
- **Only in a duplicate project.** Never touch the project with the main takes, because continuation changes scene
  settings and latents.
- **Render in timeline order.** Scene n continues scene n−1's saved latent, so a continued 9 needs the *new* 8 first.

## Steps

1. **Copy the project:**
   `duplicate_project.py --work W --name "<Song> - continuation alternates"`. It sends the session and attaches the
   track (builder-api.md quirk 5).
2. **Pick the runs.** Review adjacent scenes at the cut. Skip scenes that need a new framing before the first lyric or action.
3. **Write `spec_alt.py`** (assets/spec_alt_example.py). It imports the main spec and replaces shot 1 of each chosen
   scene with a carry-on shot plus `continue_hold`.
   - Shot 1 starts from **what is really in the previous scene's last frame**: read it on the cut sheet.
   - **The pattern:** "For the first 1.5 seconds, carrying on from the previous moment with the same <close/medium>
     framing, <exactly what the last frame shows, still happening>. At about 1.5 seconds <one smooth move into this
     scene's action>, and she {sung} from ... <d>...</d> ..."
   - Include people visible in the predecessor's final frame and describe their actions and gaze at the start of the new shot.
   - Keep approved later shot designs when building the alternate.
   - **Hold length:** 1.5 s by default, 1.0 s when the scene must reach its action quickly, and 0.4 s when the first
     line starts at 0.4 s.
4. **Apply to the copy:** `build_prompts.py --work W --spec spec_alt.py --project "<copy>" --apply 4 5 6`. This
   sets per-scene settings on the copy: `continuity_mode: latent_continuation_masked`, `latent_context_frames: 39`,
   `location_transition_preset: masked`, the full project settings, feedforward by length, and
   `minimax_h3_continuation_start_seconds` = the hold.
5. **Render in order:** `render_queue.py --work W --project "<copy>" 4 5 6`.
   - If a scene fails with **LATENT_STALE**, its predecessor was flagged dirty by an earlier re-render. Render the
     predecessor first in the copy, then the continued scene, and keep that fresh take with its matching continuation.
6. **Review each alternate** like any take, then save it with notes in `_claude_work/alternates/`
   (`scene_08_continuation.mp4` and so on), plus `NOTES.md` explaining each one and which ones belong together.
7. **Stitch the copy** for a whole comparison cut (`stitch.py --project "<copy>" --prefix FINAL_VIDEO_with_alternates`)
   and copy it next to the alternates.

Review both sides of the cut. If the held frame matches but the camera cuts sooner than the prompt requests, judge whether the cut still carries the intended action. Confirm which project the user is editing before making further changes.
