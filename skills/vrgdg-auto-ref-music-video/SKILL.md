---
name: vrgdg-auto-ref-music-video
description: Create an original music video end to end in VRGDG Builder using MiniMax H3 Reference to Video (R2V, ref to video, reference-only, no start frames). Use when the user asks for this reference-only variant of the auto music video workflow from a song, lyrics, idea or YuE2 brief, or wants its prompts, storyboard, drafts or final edit. For an explicit image-to-video or first-frame workflow use a different skill.
---

# Direct an H3 music video from references

Use this skill's own scripts. The original auto skill's planner and runner assume a scene image. Keep the project in `reference_to_video` from initial settings through the actual draft graph. Send still reference cards and locked audio. A motion-reference video is a different workflow.

## Scope and defaults

- Respect a request for planning, testing or prompts only. For a full production, continue through song, reference art, directing, drafts, review, final passes and checked exports. Review your own work unless the user asks for approval points. During an unattended run track progress and repair failures through delivery.
- Reuse the user's brief, song, style, lyrics, singer, cast, chosen preset and other instructions. Ask once about consequential open choices if interactive. If delegated, choose original ideas and use the defaults below. Avoid repeating previous characters, outfits or locations.
- Use the supplied master if present. Otherwise write an original hook and lyrics for three YuE2 takes around 2:30–3:00. Default to an adult female lead and a silent adult partner for a romantic concept when suitable. Fit casting and intimacy to the song. Introduce a band, choir or narrative cast only when it adds something. Assign singing only to the actual vocal roles.
- Offer `ORG 25/8`, `SR 25/8`, `LCA 50/3`, `AF 4/2` or `AF+ 4/2`. Default to SR 25/8 if delegated. Run `scripts/presets.py` for exact settings. The 8 in the first two names means the 8-step LoRA with four actual pass 2 steps. Keep Singularity v1.3 int8, 1280×704 pass 1, learned 1.5× latent upscale to 1920×1056, RTX VSR to 2K, warm-up 5, cooldown 0, and feedforward on both passes for scenes longer than 8 seconds unless explicitly changed. Each scene has its own latent.
- Follow [the production runbook](references/runbook.md) for file layouts, scripts, verification and recovery. Use [the storyboard example](references/storyboard.json) as a format example, invent new creative content each time.

## Direct from the lyrics

Read the lyrics, listen to the arrangement and map the emotional turn, chorus returns, quiet moments, solos and ending. Write a short treatment with an opening visual question, escalation and a concrete payoff. Design a few memorable locations with consistent architecture, scale, palette, motivated light sources and movable details. Revisit them with evolving action. Let performance and story answer one another.

Use 24 fps boundaries near downbeats and lyric gaps. Aim for 6–10.5 seconds per scene, maximum 12. Usually use three distinct framings in 8–10 seconds, two in 5–7 seconds. Hold a single shot when the action warrants it. Choose cuts from the actual music. Scene boundaries are frame-accurate. Internal prompt cuts are targets and can drift. Check both sides of each edit for stray flashes, especially when inserting drums. Avoid unplanned subsecond shots.

## Create reusable references

Make reusable identity, wardrobe, instrument, prop, environment and group references as needed. Use existing approved art first, then H3 Image or the user's requested generator. Do not create, composite, approve, select or send per-scene start frames. Use the reference budget for the people and places that matter in that scene.

- Use a photorealistic 16:9 sheet, flat grey background, natural phone-camera texture, 50 mm equivalent, three visual areas with no text, borders or grid. Left is a straight-on neck-up portrait. Middle is waist-up. Right shows full-length front and back at adult proportions with feet visible. Mask the faces outside the portrait with opaque grey circles. Keep hair, identity, body scale and clothing consistent. Review hands and anatomy at full resolution.
- Lock distinctive silhouette, hair, makeup, wardrobe, boots, rings by hand, nails and instrument details in the cast notes. For musicians show the correct instrument in the middle and right views. Make a separate instrument-free version if the story needs it. Map one version of each person. Use a matching stand mic prop card when needed.
- Keep 1–5 total images per scene, including environments and props. Give featured performers individual sheets. Combine background-only adults into a well-spaced lineup and record each person's stable ID in `members`. Check actual faces for duplicates. A character must never occur in two active cards. For a different cast combination make a new lineup. A location-only shot can use a single empty environment plate.
- Select each scene's ordered `refs` explicitly. First is usually the most important performer, but it can be a location. `<Picture 1>` always means the first selected reference. A lineup occupies one number. Reference numbers restart each scene.

## Write reference-to-video prompts

If the H3 Music Video companion skill is installed, its [music video prompt guide](../vrgdg-h3-music-video/references/music-video-prompt-guide.md) has a worked Ref2V prompt and production notes on audio routing and retakes.

Write compact, positive visual prose. Use `{id}` at the point of use in each shot, e.g. `Iris from {lead}` and `the casting floor from {hall}`. The compiler looks up positions and generates native `<Picture N>` tags, the `detailed_description:` opening, shot numbers, timed camera cuts, and vocal tags. Do not type picture numbers into the storyboard. Bind each person by name and role and describe their visible action. Treat a sheet as one identity and an environment as a place. Leave the sheet layout, masks and studio background out of the video prompt.

**Shot 1 creates the composition.** Specify camera height, distance, angle, foreground, screen positions, lighting, expression, physical action already happening and how the camera moves. Reference images supply design information. Never instruct H3 to begin on a picture, animate an image, preserve a source composition or continue from a supplied frame. There is no pixel-locked opening.

Example of compiled framing with a singer, drummer and location in slots 1, 2 and 3

```text
detailed_description:
The target video is in a photorealistic cinematic music-video style.

[Shot 1] Eye-level medium two-shot inside the bell foundry from <Picture 3>. Iris from <Picture 1> braces against a copper stand microphone at screen left. Sol from <Picture 2> drives a rolling fill behind her at screen right. The camera moves right past a hanging chain as a stripe of skylight travels across the toms.

[Shot 2] At 00:03.000, the camera cuts. From rim height, the descending stick of Sol from <Picture 2> strikes the copper tom. The lens tilts with the rebound to catch the cymbal flexing.
```

- Carry forward pose, gaze, light, position, instrument and motion at the cut. Change angle, scale or viewpoint. Favor expressive medium shots and tactile details. Use wide shots sparingly. Motivate a dolly with foreground parallax or a reveal. Give the performer specific physical business on the beat. Keep a vocal mic at singing distance throughout each audible phrase.
- Describe only what is in the shot. Mention jewelry and nails only when the relevant hand is visible. Use affirmative action for listeners. Keep negatives, forbidden-object lists, jaw directions and exaggerated mouth instructions out of H3 prose. Avoid static posing, repeated angles and digital zooms.
- For visible singing, use locally aligned word ranges and an emotional cue. The compiler adds `sings in sync with <Audio 1>` and timed `<d>` words. This refers to the locked input. Do not add a separate reference-audio clip. Match the guide to active performers in each shot. Preserve the master for the edit.

## Review and deliver

Inspect actual drafts, including transitions, first and last frames, identities, hands, performance emotion, microphone distance, lip and instrumental sync, camera motion and framing. Fix problems by changing the relevant prompt, reference assignment or audio and rerendering. Preserve good shots, old takes and the edit map. Do not conceal defects with trims, inserts or speed changes. Recheck after pass 2 and after stitching. Deliver playable local links to the plain and FX masters plus the handoff and any requested review files. State actual verification and unresolved defects. Never claim queued work is finished.

