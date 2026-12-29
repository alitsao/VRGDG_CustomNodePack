---
name: vrgdg-builder-api
description: Run the VRGDG Video Builder from chat through its Agent API (/vrgdg/api/v1) - create and inspect projects, attach songs and lyrics, build the timeline, characters, locations and RefMods, story, MiniMax H3 prompts and settings (2 Pass, built-in audio, between-scene continuity, RefMod pipeline), render scenes one at a time, re-trim and pick takes, stitch and report. Use whenever the user asks Claude to do something in the Video Builder, to make or fix a music video or short film with it, or to check on a Builder project or render.
---

# Run the Video Builder from chat (Agent API)

Before writing prompts for a MiniMax H3 music video through the Builder, use the [H3 music-video prompt guide](../vrgdg-h3-music-video/references/music-video-prompt-guide.md) to choose the mode and plan the shots.

The user talks; you drive the Video Builder through its REST API. Everything you do must leave a project that opens
in the Video Builder as if it had been built there.

## Before anything

1. **Read the endpoint list** once per session: `Api_Endpoints.md` in the node pack
   (the folder configured as `VRGDG_NODE_PACK`). It is generated from the
   router, so trust it over memory. `agent_api/openapi.json` has the exact bodies.
2. **Pick a transport.**
   - If `mcp__vrgdg__*` tools are present, use them. The named tools (`project_create`, `video_render`, `job_wait`...)
     plus generated `api_*` tools cover every endpoint.
   - Otherwise use the helper next to this file. It needs only the standard library:
     `python "<skill>/scripts/vb.py" GET /health`. Run it with
     `..\..\..\python_embeded\python.exe` from the pack folder, or with any Python 3.9 or newer.
     - `--json '{...}'` or `--json-file f.json` sends a body. On Windows, use `--json-file` for anything with quotes in
       the text.
     - `--if-match auto` handles revisions.
     - `--wait` follows a job and streams its log.
     - `WAIT <job_id>` re-attaches to a running job.
     - `BUSY` reports whether ComfyUI or the API queue is busy.
3. **Check:** `GET /health`, then `GET /llm/active?project_id=<pid>` before any LLM step.

## Ground rules (non-negotiable)

- **The user owns ComfyUI.** Never start, stop, restart or close ComfyUI or LM Studio. Never call `/free`,
  `/llm/unload`, `/interrupt` or `/jobs/{id}/cancel` on a job you did not start, unless asked.
- **If the user says they are working or rendering, make no API calls at all**, not even reads, until they say go.
- **Before every GPU job**, run `vb.py BUSY` or check `GET /health` `queue_depth` and `GET /queue`. If anything else is
  running, tell the user and wait. Never queue behind their render without asking.
- **One GPU job at a time.** Wait for each job to reach `succeeded`, `failed`, `cancelled` or `interrupted` before the
  next. LLM jobs count too, because they share the GPU with LM Studio.
- **Never change the LLM.** Use what is loaded. On `503 LLM_UNAVAILABLE`, ask the user to load a model.
- **Only the API writes project files.** Never write `vrgdg_builder_session.json`, `storyboard.json` or any other
  project file by hand. The node pack code is read-only for this skill. If an endpoint is missing or broken, say so and
  offer a code fix as a separate task.
- **Confirm before anything costly or destructive:** batch renders (give the scene count and an estimate of about
  7-10 min per 2-pass scene), `DELETE`, `timeline/bulk` `replace`, `replace_existing: true` on prompts, and stitching
  over an existing final. A single scene render the user asked for needs no confirmation.
- **On a failed call,** read `error.code`, `error.message` and `details`, fix the cause once and retry. If it fails
  again, report the exact error. On `409 REVISION_CONFLICT`, someone (often the user in the Builder UI) saved: re-read,
  then redo your change.
- **The Builder UI may be open.** If the user has the project open, ask them to reload it after your changes, and
  never edit while they edit.

## How chat maps to the API

| The user says | You call |
|---|---|
| "what projects / status of X" | `GET /projects`, `GET /projects/{pid}/summary`, `GET /projects/{pid}/scenes` |
| "new project for this song" | `POST /projects`, `PUT /audio`, `PUT /lyrics`, `POST /timeline/from-lines` (job) |
| "show me scene 5" | `GET /scenes/5`; view its thumbnail or video frames (see QA) |
| "change the settings" | `GET /settings/minimax-h3/schema` for valid values, then `PATCH /settings` |
| "add character / location" | `PUT /references/subjects/{rid}` or `.../locations/{rid}` (send the full card), `.../describe` (job) |
| "who is in which scene" | `GET`/`PUT /references/scene-mapping`, or `POST /references/assign-scenes` |
| "write the story / beats" | `PUT /story/settings`, `POST /story/arc`, `.../brief`, `.../beats` (jobs) |
| "write the prompts" | `POST /minimax-prompts` (job), or write them yourself (see Prompts) |
| "render scene 3" | `POST /scenes/3/video/render` `{"mode":"minimax_h3"}` (job) |
| "re-roll it" | change the prompt (`PUT /scenes/3/prompts/minimax_h3_prompt`), then render again |
| "trim / use the earlier take" | `GET /scenes/3/video/takes`, `POST /scenes/3/video/trim` or `.../video/select` |
| "stitch it" | `POST /stitch` (job), `GET /finals` |
| "what's it doing" | `GET /jobs?project_id=..`, `GET /jobs/{id}`, `GET /jobs/{id}/log?since=n` |

Paths above are short for `/projects/{pid}/...`. `{sid}` is a scene id or its 1-based number.

## Workflows

### A. Music video from a song (the playbook)
Follow `MUSIC_VIDEO_AGENT_PROMPT.md` in the pack: it gives the exact calls and arguments. Ask the user for whatever is
missing: song path, lyrics, character image, location theme, story idea, scene length range, style. Then:

1. **Project and settings.** `POST /projects`, then `PATCH /settings`:
   `{"project":{"video_engine":"minimax_h3"},"minimax_h3":{"video_mode":"reference_to_video","render_pass":"two_pass","resolution_preset":"2k"}}`.
   Check it with `POST /settings/preflight`. `render_pass` values are `single`, `two_pass` and `three_pass`; `three_pass` is the 2 Pass Advanced option (base render plus MMH3 tiled upscale). Never call it "3 pass" to the user.
2. **Song and timeline.** `PUT /audio`, `PUT /lyrics`, then `POST /timeline/from-lines` with min and max seconds.
   Check every scene is inside the range and that the lyrics are on the scenes.
3. **References.**
   - Add the character: `PUT /references/subjects/{rid}` with `image: {"path","name"}`. Then `POST .../describe`.
   - Add locations: `POST /references/locations/extract` with the `style_theme`.
   - Map them: `POST /references/assign-scenes` (character `blocks` size 1000, locations `blocks` size 4,
     `replace_existing`).
4. **Story.** `PUT /story/settings`, then `story/arc`, `story/brief` and `story/beats`. The LLM writes these; you
   supply only the idea unless the user asks you to write it.
5. **Prompts.** `POST /minimax-prompts`, then read `failures`. Spot-read 2-3 prompts against the prompt rules
   (`references/h3-prompt-rules.md`). Fix bad ones yourself.
6. **Test before the batch.** Render 1-2 representative scenes, QA them, show the user, then confirm the batch. Render
   the remaining scenes one job each, in timeline order, and QA each one.
7. **Finish.** `POST /stitch`, then report the final path, its length against the song, and any scene that needs
   attention.

`POST /pipelines/from-song` and `pipelines/build-full-video` do the whole thing in one job. Use them only when the
user wants hands-off, because you cannot QA between scenes. `GET /pipelines/plan` gives a free dry run.

### B. Short film or dialogue scenes (ideas from vrgdg-h3-film)
- **Settings.** `audio_mode: built_in_audio` with Single or 2 Pass (2 Pass Advanced is input audio only). Use one
  fixed `seed` for every scene, because the seed holds the voices. Re-rolls change the prompt, never the seed.
- **Silent timing.** With no song, use `POST /audio/silent` with the film's length. Lay out the scenes with
  `POST /timeline/bulk` (`mode: durations`). Keep scenes at most 8 s, with at most 3 people per shot.
- **Prompts are yours.** The API prompt writer only knows singing and no-lip-sync, so write dialogue prompts yourself:
  1. Read `GET /scenes/{sid}/prompts/context?kind=minimax` for the cast, the `<Subject N>`/`<Picture N>` order and the
     character budget.
  2. Build the prompt with `POST /scenes/{sid}/prompts/minimax/assemble` (`shots`, `save: true`). It adds the subject
     definitions and the soundscape.
  3. Check it with `.../minimax/validate`.
- **Voices.** Write one voice description per character, pasted word for word into every scene. Allow at most one
  male and one female speaker per scene.
- **Leave about 1 s of silence after the last line.** The full rules are in `references/h3-prompt-rules.md`.

### C. Fixing a scene the user doesn't like
1. Look first: view the frames (QA below) and say what is wrong in one line.
2. **Bad ending or start, good take:** `GET /video/takes`, then `POST /video/trim` with `take` and `start`.
   Prefer `to_end: true` so the take keeps its natural ending.
3. **Wrong content:** change the shot wording (framing, action, blocking), `PUT` the prompt, then render again. Never
   change the seed or the voice text.
4. **An older take was better:** `POST /video/select` with its `source_path`.
5. **Colour jump at a cut:** `POST /video/match-start-color` (job).
6. Fix one note at a time and show each result, unless the user asks for autonomous work.

## Between-scene continuity (new)

`continuity_mode` is set for the whole project in the `minimax_h3` settings group. To set it for one scene, PATCH
the scene with `{"use_scene_minimax_h3_settings": true, "minimax_h3_settings": {...the full scene settings...}}`.

| `continuity_mode` | What it does | Limits |
|---|---|---|
| `off` | Every scene starts fresh. | |
| `spatial_reference` | Sends the previous scene's last frame as an extra reference picture: same place and people, new framing. | Standard pipeline only. |
| `exact_start_frame` | Starts exactly on the previous scene's last frame. | Standard pipeline only. |
| `latent_continuation` | Continues from the previous scene's saved latent. | |
| `latent_continuation_exact_frame` | Latent continuation pinned to the exact last frame. Use it for "pick up exactly where we left off". | |
| `latent_continuation_masked` | Copies a protected head of the predecessor's latent (39, 90, 141 or 192 frames) into the new clip, then continues with one smooth move. Pair it with `location_transition_preset: "masked"`. | Single and 2 Pass (not 2 Pass Advanced). The old `latent_continuation` / `latent_continuation_exact_frame` values now map to it. |

Other settings in the group:
- `latent_context_frames`
- `location_transition_preset`: `normal`, `surreal`, `cinematic`, `inner_world`, `match`, `motion`, `creative_auto`,
  `masked` or `custom`, with `location_transition_custom` for `custom`.
- `continuity_prompt_from_last_frame`

**Latent rules.**
- Every latent mode needs scene n-1's latent on disk and up to date. The render refuses with
  `409 PREDECESSOR_MISSING` or `409 LATENT_STALE` otherwise.
- So render continued scenes **in order**. After changing or re-rendering an earlier scene, check
  `GET /latents/dirty`, then `POST /latents/rebuild` (a GPU job; confirm first) or re-render.
- Start a continued shot from rest, because a sudden first move lurches. With built-in audio, open its first line with
  `<breath>`, because the sound starts inside the hidden warm-up.

**Not in the API yet. Tell the user, and don't fake these by editing files:**
- The per-scene **continuation direction** (`minimax_h3_continuation_direction`) and the per-scene **location
  transition** fields cannot be PATCHed. Set them in the Builder's MiniMax panel.
- Server-written prompts get no continuity block. When a scene continues, write the bridge yourself: state where
  everyone is at the first frame (matching the predecessor's last frame) and the one move that follows. Then `PUT` the
  prompt.

## RefMod pipeline (new)

- **What it is.** The project renders from saved RefMods (`models/refmods/<type>/<name>.safetensors`) instead of
  reference images.
- **Switching on:** `PATCH /settings` with `{"minimax_h3":{"pipeline":"refmod"}}`. This forces `reference_to_video` and
  Single or 2 Pass. Continuity is limited to `off` or a latent mode, and scene images are not used.
- **Listing:** `GET /refmods?folder=identity`. Folders are `identity`, `clothing_men`, `clothing_women`, `background`,
  `style`, `pose_motion`, `generic`, `object`, `prop`, `vehicle` and `creature`.
- **Labels.** Each card becomes `<Video n>` or `<Picture n>`, depending on its kind. They are numbered per kind in this
  order:
  1. characters;
  2. extras;
  3. clothing;
  4. objects, props, vehicles and creatures;
  5. background;
  6. style.

  Cards at strength 0 are skipped. Prompts must use exactly these labels, so check every saved prompt's labels against
  the scene's cast before rendering.
- **Budget.** Warn above 6,000 tokens per scene. A character under half the strongest one (tokens x strength) tends to
  be duplicated.
- **Gap: the API cannot create RefMod cards.** `PUT /references/subjects/{rid}` keeps only the standard fields and drops
  `source`, `refmod`, `wears` and `clothing_set`. Ask the user to pick RefMods on the cards in the Reference Builder.
  After that you can map scenes (`PUT /references/scene-mapping`), write prompts, render and stitch.

## Reference cards: always send the whole card

`PUT /references/subjects/{rid}` (and `/locations/{rid}`) **resets any field you leave out** to its default. A rename
would otherwise wipe the description, voice and image. To change a card:
1. `GET /references`.
2. Copy the full card.
3. Change the field.
4. `PUT` the whole card back.

## QA (do this for every render you start)

- **Length.** `GET /scenes/{sid}`: `video_path` is set and the clip length matches the scene within about 0.1 s.
- **Look at it.** Extract frames from the clip (the file is on disk) with ffmpeg on the CPU and view them. Never use
  the GPU while ComfyUI renders. Check these frames:
  - 8 frames across the clip;
  - frame 0;
  - the first 25 frames, for a character staring into the lens;
  - the last frame.

  Check faces, clones in crowds, garbled text, stray props, eyelines, mouths moving on the right person, and the
  singer's framing (never wider than full body).
- **Across cuts.** Compare scene n's last frame with scene n+1's first: positions, props, wardrobe, who is present.
- **Report.** Give one or two lines per scene: what you saw and what you'll do. Never accept a visible flaw as minor
  without telling the user.

## Reporting

After each step, say in one or two lines what ran, the result, and any warning. At the end, report:
- the final video path and its length;
- the scenes rendered and the re-rolls with their reasons;
- anything left for the user to do in the Builder UI (RefMod cards, continuation direction, transitions).

## Related skills

- `video-director`: shaping the concept and prompts with the user before building.
- `vrgdg-h3-film` and `builder-h3-film`: the older script pipeline, outside the API. Use them for score generation
  (Music 3), Whisper and voice QA, and sample-accurate dialogue assembly, which this API does not do.
