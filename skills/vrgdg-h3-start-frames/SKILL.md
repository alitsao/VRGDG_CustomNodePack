---
name: vrgdg-h3-start-frames
description: Make start frames (first frames for image-to-video scenes) with MiniMax H3 Image in the user's ComfyUI for any music video or film, in any style or genre - Claude writes every prompt from the user's character sheets, story and notes, locks the project's look (light, places, photographic style) on frame 1 with the user, then renders 3 versions per scene, builds a contact sheet, plays a sound and waits for the user's pick before the next scene; approved frames stay in the frames folder, rejects move to a "not used" folder. Use it whenever the user wants start frames, first frames, keyframes or "images for every scene" made with H3 Image / the H3 image edit model, wants a frame redone ("redo 14 from a lower angle"), or gives a folder of character sheets and a story or song and asks for the images before any video - even if they only say "make the images".
---

# H3 Image start frames

When turning approved images into H3 music-video footage, use the [H3 music-video prompt guide](../vrgdg-h3-music-video/references/music-video-prompt-guide.md) to plan the opening and transition into the first action.

This is a **method**, not a look. It is how a natural-light example's 27 frames were made: lock the look first,
then one scene at a time with 3 versions and the user's pick. Every project brings its own style, places, characters
and light. **Never carry another project's wording, look or story beats into a new one.** Write everything from this
project's notes, sheets and brief.

Claude writes every frame's prompt by hand and renders it with H3 Image directly through ComfyUI (not the Builder
preset). The user approves the frames scene by scene. Video comes later, with another skill.

## 0. Ground rules

- **The user's notes override this file.** Read every text or markdown file in their folder first. Where a note
  disagrees with a rule here, follow the note and say so in one line.
- **One scene at a time in review mode.** Render a scene's versions, show them, wait for the pick, then write the
  next. No video until every frame is approved. Render ahead only when the user says so (e.g. "do the rest while I'm
  away"); they pick later.
- Never start or stop ComfyUI, and never queue while it is busy with someone else's job (`frames.py` waits for an
  empty queue). The script frees RAM and VRAM before and after each image.
- **Don't work around reference problems.** If a sheet is wrong or missing something, list what to fix with full
  paths and let the user make a fixed sheet. Never crop or edit their sheets.
- Usage is limited: keep replies short and send long work to background scripts. Look at the contact sheet, one image
  per scene, rather than each frame.

## 1. Files

Work folder = `<user folder>\_claude_work\`:
- `frames.json`: the frames, read by the scripts. The shape is in `assets/frames.template.json`.
  - `project`, `refs_dir` (the sheets folder), `out_folder` (`"<Title> frames"` under ComfyUI `output\`).
  - `settings`: only keys that differ from the defaults (section 3).
  - `blocks`: locked text, used as `{NAME}` inside prompts. Typically the project's `LIGHT` and `STYLE` sentences,
    one block per location, and one look line per character. Choose whatever names suit the project.
  - `frames`: `"ID": {refs, prompt, note, optional seed/settings}`.
  - `approved`.
- `STYLE.md`: the locked look with the blocks word for word, plus every rule and approval the user gives during the
  project, appended as they happen. A later session resumes from it.
- `prompts\sNNNN.txt` (the text actually sent, with its seed) and `review\sNN.jpg` (contact sheets) are written by
  the scripts.

**IDs:** scene × 100 + version. `301`-`303` are scene 3's three versions. Use 311+ for a new round of ideas on the same
scene, so the IDs show which round a version came from. Files: `output\<out_folder>\s0301_00001_.png`.

## 2. Scripts (portable Python, standard library)

```
Run these commands from this skill's directory. Set COMFYUI_DIR and VRGDG_NODE_PACK before rendering.
python scripts/frames.py WORK 301 302 303            # render, contact sheet review\s03.jpg, sound
python scripts/frames.py WORK scene 3                # every id of scene 3
python scripts/frames.py WORK 302 --offset 7         # same words, new seed (clones, extra limbs)
python scripts/frames.py WORK 301 --dry              # print the expanded prompt + refs, queue nothing
python scripts/approve.py WORK 3 s0302_00001_.png    # record the pick, move scene 3's other renders to "... - not used"
```
Run renders in the background (about 1-2 min per image) and say which IDs are rendering. Edit `frames.json` with
the Write/Edit tools. Run `--dry` after every edit: it fails on an unknown `{BLOCK}` and warns when a reference
picture has no "Picture N" line.

## 3. Settings

The defaults in `frames.py` are an H3 Image starting preset:
- template `Workflows\UsedForUIDoNotTouch\minimax_h3_image_edit_API.json`
- 8 steps, CFG 1, euler / beta
- LoRAs `minimax_h3\Seedreamstyle_H3_Resume_6K` 0.3 + `minimaxh3_image_Enhancer_20` 1.0, no DMAD
- 5472×3072, then RTX VSR to 1920×1080
- seed = `seed_base` + ID (set `seed_base` per project, e.g. from the date)

If the user's notes or a settings file name other values, put them in `settings`. Examples the user has used:
`"sampler_name": "lcm", "scheduler": "beta57"`; Enhancer LoRA only (`"loras": `).
For portrait or vertical videos, change width/height and final_width/final_height together.

## 4. Steps

1. **Read the folder.** Read the notes, story, lyrics and cues. Look at each sheet once and write a look line for every
   character: hair, face, makeup, wardrobe and anything distinctive. Note which sheet variant belongs to which part of
   the story (outfit changes, before/after looks). If there is no story or scene list, propose one and wait for
   approval.
2. **Scene list in STYLE.md**: number, place, who is in it (and in which look), what happens, and what the one start
   frame shows. Track continuity: who may appear when, and when looks change.
3. **Lock the look on frame 1.** Build the light and style wording from the user's style notes and the song's mood.
   Render frame 1 in 3-6 variants with **the same seed and composition**, changing only the light/style text (IDs
   101-106). The user picks one, and those sentences are frozen **word for word** as blocks. After that only the
   per-frame details change: the light source and its direction, the time of day where the story moves.
4. **Per scene:** write 3 versions with **different camera ideas** (e.g. low angle through a foreground layer, tight
   profile, high and looking down, over the shoulder). Run `--dry`, render, then look at `review\sNN.jpg` and check
   it (section 6). Tell the user the IDs, one line each on what differs, and anything you spotted; then wait. They pick,
   ask for changes, or delete files themselves (a missing file means rejected). Run `approve.py` on the pick and
   append any new rule they state to STYLE.md right away.
5. **Done** when every scene has an approved frame. Hand off to the video skill the user names (usually
   `vrgdg-h3-image-ref-video` / `vrgdg-builder-api`). Approved frames used as references by later frames must stay
   in the frames folder.

## 5. Prompt structure (in this order, plain sentences, positive wording only)

1. **Pictures.** One line per reference: "Picture 1 is the character sheet of <name>: <what its panels show>." For a
   group sheet: "Picture 2 shows <the group>; it only shows what they look like. From left to right: <each person in
   brief>." Then a head count: "She is the only person in the image." or "Exactly N people are in the image, each
   once."
2. **Place**: the location block in words. Then "The people are part of the place, lit by its light."
3. **Camera and composition**, concretely: crop (close-up / chest-up / waist-up / knees-up / full body), camera
   height and angle, lens feel, who sits where in the frame, the foreground layer, what the edge cuts off.
4. **Pose, gaze, expression, hands**: which hand does what, where the eyes point ("past the right edge of the
   frame"), and a plain emotion. Name the hand that holds a prop and where the prop sits in the frame. When a person
   faces the camera, their left is on the frame's RIGHT.
5. **Look line** for each visible person, covering only what is inside the crop, then "Keep <her face, hair and
   outfit> exactly as in Picture 1."
6. **Light**: the locked light block plus this frame's source and direction, saying where the light falls and where it
   falls off.
7. **Style sentence** (locked) last.

## 6. General H3 Image rules (true in any style)

References
- **Never use an earlier image as a background reference for a new scene.** H3 pastes the new people into the same
  background. Describe the place in words from a clearly different angle, with the character sheets as the only
  references. The exception is **the same spot and the same moment** (a reverse angle or a cut-in): "Picture 2 is the
  previous shot of the same moment … This is the reverse angle: the camera has moved around to the front of her."
  That keeps the place, light and props consistent.
- A background group goes in as one group sheet, with an exact count and every look named. Use individual sheets
  only for people in the foreground.
- Use the sheet variant that matches the moment. Never describe a change that no sheet shows.
- Leave the location image out when you want a new camera angle in a known place. Describe the view instead.

Light
- A light source outside the frame is described as light, e.g. "warm light from low on the left". Naming the object
  (lamp, candle, window, neon sign) gets it drawn into the frame.
- Give the light a believable source and direction, with falloff. Glowing haze behind people, a rim light on every
  edge, or an even colour wash read as fake.

Composition and anatomy
- Describe only what is inside the frame, in the pose and in the wardrobe list. A boot listed in a knees-up shot comes
  back floating. Keep main characters medium or closer, because faces blur when they are small in the frame.
- Raised arms stay in front of the body (hand in the hair, on the jaw, on a hip). Never a hand gripping something
  behind a twisted torso, and never both hands flat on a wall overhead.
- Never shoot a lying figure from overhead. Use a side view at floor level, with "her face upright in the frame".
- For dips, lifts and dance poses, say which foot is on the floor and which leg is lifted, and add "She has exactly
  two legs."
- A prop is held in a named hand at a named height. Hanging objects get a visible cord or hook and a stated height.
- Transformations and outfit changes don't happen inside one still. Pick a frame that hides the change, and let the
  video do it.
- Vary the camera from frame to frame. The user rejects runs of eye-level medium shots.

Faces and words
- For singing scenes, a relaxed closed-lip start is preferred. An open mouth is acceptable; don't re-roll for it.
- No figurative eye words ("fire in her eyes" gives glowing eyes). Joy and laugh words give cheesy grins. Use plain
  words: "an intense look", "a soft, calm look".
- Positive wording only, no "slow"/"slowly", no quoted lyrics, no extra style boilerplate beyond the locked blocks.

Check every contact sheet for
- head count and clones (fix with `--offset`, or add "no one else in …"),
- hand and leg count, an upside-down face, a floating prop, stray text,
- one outfit per person, wardrobe as on the sheet, duplicated props.
Report what you saw. Don't re-roll small things the user may accept.
