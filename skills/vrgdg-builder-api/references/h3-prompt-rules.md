# MiniMax H3 prompt rules

Check the assembled prompt before rendering. For music videos, follow the active skill’s rules for timed sung lines and driving audio.

## Format
- A reference-to-video prompt has six sections:
  - `subject_definitions`
  - `summary`
  - `retention_analysis`
  - `detailed_description`, with `[Shot N] At MM:SS.mmm,` cuts
  - `overall_soundscape`
  - `non_diegetic_music`

  `minimax-prompts` and `prompts/minimax/assemble` add the definitions and the soundscape. Keep the whole prompt under
  7,000 characters, and check it with `prompts/minimax/validate`.
- Picture numbers follow the order the images are sent, from `prompts/context`. In the RefMod pipeline they are
  `<Video n>` / `<Picture n>` labels, so match them exactly.
- A singing scene says the words: `<Subject 1> (Name) sings the lyric line, "exact words"`.

## Content
- **Positive-only.** Outside quoted dialogue, never write no, not, never, without, avoid or nothing. H3 renders whatever
  is named. Describe what IS there: write "her gaze rests on the window", never "she doesn't look at the camera".
- **Describe only what is in frame.** Describing an off-screen thing (a voice AI's screens, a phone in another room)
  puts it in the shot. For a voice-only character, define only the voice and where the sound comes from.
- **Gaze.**
  - H3 loves the lens, so give every character an off-camera gaze target, in frame terms. Write both directions, for
    example "glances to her right, toward the left edge of the frame".
  - A speaker's eyes stay on the listener, framed from the side or over the shoulder.
  - Front-facing reference sheets make clips open on a lens stare. Use profile, over-the-shoulder or from-behind
    framing for anyone who must not look at the camera, and scrub the first 25 frames.
  - Look into the lens only for deliberate direct address.
- **Framing.** Use medium shots or close-ups whenever someone sings or speaks. Keep the main singer at full body or
  closer **at all times**, because far faces garble. Save wide shots for silent moments with no main singer.
- **No microphones** on singers.
- **No tears and no wet words** on faces: wet, moist, glistening, dewy, sweat, damp, rain-soaked or tearful. Show
  emotion through awe, joy, defiance, calm or longing, and vary it across the video.
- **Crowds.** Describe at most 3 extras as clearly different people (age, hair, clothing colour, position), and keep the
  rest as soft out-of-focus silhouettes. Otherwise H3 clones faces.
- **At most 3 characters per shot.**
- **Locations are 3D spaces, not backdrops.** Place each person somewhere inside the location (foreground, midground,
  background) and move the camera through it. Never call the plate a "backdrop" or "background image".
- **Close-ups** name what is behind the face, or the grey reference backdrop leaks in.
- **Text** garbles: keep signs and screens unmarked.
- **Two-shots** need explicit blocking: "A on the left of the frame and B on the right, just the two of them".
- **Singers act.** Put delivery tags inside the sung line and give each shot a facial-emotion direction. Spell out the
  mouth movement too: lips, mouth and jaw visibly forming the words in time with the audio.

## Dialogue and built-in audio
- **Voices.** Use one seed for the whole film, and paste each character's voice description word for word everywhere.
  Never paraphrase it, and never add timbre words to the delivery.
- **At most one male and one female speaker per scene,** or H3 swaps their voices.
- **Male voices flip female** with soft, gentle, sweet, whisper or lullaby delivery, when only a woman is on screen, or
  when the line runs past a cut to a woman. Use "deep, low" wording, show the voice's source in frame, and keep the
  whole line in one shot.
- **Tags.**
  - These work: `<breath>`, `<sighs>`, `<chuckle>`, `<laughs>`, `<gasp>`, `<whisper>`.
  - These get **spoken aloud**: `<pause>`, `<softer>`, `<catches breath>`, `<pants>`, `</whisper>`. A bare "..." gets
    invented words, so use `<breath>` for a pause.
- **Silent people** on screen each get their own sentence by name: "Ray's lips stay pressed together". A generic
  "everyone is silent" is ignored.
- **Silent scenes** keep voice words (murmur, whispers, static, crackle) out of the sound line, or H3 invents speech.
- **Tail.** End the last line about 1 s before the clip ends, followed by a silent beat, plus a `<breath>` after the
  last line as padding. H3 stretches speech to fill the clip.

## Re-rolls and trims
- **A re-roll needs a prompt change,** because the fixed seed renders the same take again. Change the framing, action
  or blocking, never the seed or the voice text.
- **Keep the take's natural ending.** Trim with `to_end: true`. Take the dead air out at a shot cut, never from the end
  of a line.
- **Partial re-roll.** When the first shots are good, keep them: trim before the flaw, then render only the remainder
  as a latent continuation (`latent_continuation_exact_frame`) with a prompt covering the remaining shots.
- **B-roll** is one continuous shot with no cuts, and must say so explicitly. Keep the character moving the whole time,
  never frozen.
- **Style references** give camera and movement style only. Never copy their scenes or set pieces.
