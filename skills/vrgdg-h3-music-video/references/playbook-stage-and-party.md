# Playbook for band performance and story scenes

Use the current brief to decide how the performance and story relate. Return to a stable stage layout for the band, then use a distinct action or interaction in each story scene.

## Prepare the project

- Confirm the track, stems, brief, style choices, and approval points. Work against the isolated lead vocal for alignment. Check chants and sustained notes against the actual stem.
- Use `GET /projects/<id>/settings` to verify the effective model, steps, LoRA, and denoise before a queue. For an example preset see [Builder API](builder-api.md). Scene overrides need the full settings object.
- Leave room for the last scene in the rendering track. Use a padded copy if a scene extends beyond the song.
- Keep one clear look for each character. Use the three-panel face, waist-up, and full-body format. Lead with identity-defining details such as a mask. Put instruments in the performance prompt so clean character cards work offstage.
- Use a rear-view reference when clothing visibly differs from the front. Review location plates for objects the model may copy into the frame.

## Plan musicians, guests and action

- Map each musical part from the stems. Feature the player or vocalist whose part is active and time cuts around sung phrases.
- Lay out a fixed stage map. Name each player's position and the drummer's seat at the kit. Describe the relationship between the stage and audience so a new angle preserves the geography.
- Open a wide performance shot with a camera move or cut quickly to closer framing. Anchor a close shot of the singer at chest or eye level. Describe where a moving shot ends.
- Name who appears on a group card in the current scene, where each person stands, and where each one looks. Separate foreground characters spatially and use soft background figures for depth.
- Keep prop actions small and visible. Say when the prop enters a hand, moves, or is set down. Describe what remains visible after a reveal or an exit.
- If the lead is off-screen while the song continues, use a vocal-free render track or gate that passage with `vocal_gate.py`. Describe the visible listener's lips at rest.

## Write and inspect each prompt

Start with [the six-section prompt format](prompt-writing.md). Give each shot an opening frame, reference, physical action, eye line, and the camera's endpoint. Keep movement and positions continuous when a cut shows the same moment. A change of angle preserves the layout and where the actor was at the cut.

For a camera reveal, establish the next subject just outside one edge. Describe the first subject moving out of frame as the next enters, then state the exact closing composition. A hard cut with explicit left-right positions is a useful fallback. Near the lens, one deliberate gesture is easier to read than several rapid repetitions.

Use scene-relative cues for sung words. A wordless note can carry timing and emotion without invented lyrics. Named silent performers get individual closed-mouth direction. Check the complete assembled prompt and its reference order before rendering.

## Render, check and revise

- Use the review mode selected for the run. Review mode finalizes approved drafts. An unattended run uses the guarded queue and records retries and final selections.
- Clear available memory between renders when ComfyUI is idle. For a scene with many references, use the configured `match` size if full-size inputs exhaust memory. Follow the queue's retry limit.
- To repeat a take, read the actual pass-1 and pass-2 seed values from the saved draft workflow. The project seed can differ.
- Compare the first and last frames, cast count, costumes, props, lip-sync, and camera move. Run `frame_check.py` to catch doubled frames that sparse contact sheets miss.
- Match the take in the final edit before diagnosing a scene. Record any replacement in a project copy and check the result in context.
- For one bad shot in an otherwise approved scene, trim a replacement to the shot's exact frame count and keep the original audio. Use `splice_scene.py` for the finished scene. If rescaling mixed inputs with FFmpeg, check whether filter reinitialization drops frames.
- Verify cut points, full-track sync and frame count after stitching. Record settings and any watch-list items in the handoff.

For a release post, use the approved cut and [social kit](social-kit.md). Confirm that any shared workflow uses the model and settings described in the post.
