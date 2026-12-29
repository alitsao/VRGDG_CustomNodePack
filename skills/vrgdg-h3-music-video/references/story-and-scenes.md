# From story and song to a scene plan

## 0. Choose a video structure

| Shape | How to plan it |
|---|---|
| Narrator gags | Give each verse scene one visible gag. Return to the band for choruses and an instrumental break. |
| Performance | Establish a stage and let the singer move through nearby locations between band scenes. |
| Story | Map a short arc onto the song's sections. Reserve a clear turn for the bridge and a payoff for the ending. |

For connected shots, try two to four shots in a scene of up to 12 seconds, subject to pass-2 memory. Use stem activity to feature the lead instrument and backing singers. Plan masked continuation where an action crosses a scene boundary. A separate tail scene can give the final image room to breathe.

## 1. Read the song's structure first

- **Time every word:** run `align_lyrics.py` and `vocal_activity.py`, and list the sections with their times.
- **Find the instrumental gaps:** they are where B-plots and silent comedy go.
- **Find the held notes:** Scribe under-reports them, so check the vocal stem.
- **Find the repeats** the lyrics file lacks: align_lyrics prints them as extra_sung.

## 2. Map the story beats onto the sections

Use verses to introduce and develop the action, choruses for the visual hook, and the bridge for a change of pace. Intercut performance and story in the final chorus when their energy matches.

- Use `full` audio with a lyric cue in every sung shot.
- Use an instrumental gap for action involving other band members. When the lead is off-screen over a sung passage, render with `inst` audio and keep the full song in the final edit.
- Give the final beat a clear physical state to cut from or hold.

## 3. Scene lengths and boundaries

- **Scene length:** 4.5–7.5 seconds often fits two or three shots. Use longer scenes for continuous action when memory permits.
- **Feedforward:** `build_prompts.py` applies it per scene for scenes over 8 seconds.
- **Boundaries:** Cut in vocal gaps. Use `setup_timeline.py` to catch boundaries that split a word.
- **A line longer than one scene:** split it at a natural breath. shot_lyrics.py shows where.
- **Instrumental bridges** of 2.6–3.9 s make good one-shot gag scenes.
- **Write timeline.json** as `{"scenes": [[start, end, "label or lyric words"], ...]}` in full-track seconds,
  contiguous from 0 to the end of the full track. With an intro, the song starts at intro_seconds.

## 4. Choosing each scene's setup

- **Cast:** only who is on screen, at most 4. Every extra person costs prompt length and identity stability.
- **Variant:** `stage` for performance shots, which means instruments plus the mic; nothing for everywhere else.
- **Location mode:** `composition` for 3–4 hero shots that copy a location image's staging; `environment` for the
  rest (prompt-writing.md section 4).
- **Audio:**
  - `full`: the singer is visible while vocals play.
  - `inst`: the singer isn't on screen. Renders against the vocal-free track.
  - `dialogue`: intro and outro.
- **Props:** decide when a prop enters the story (a theft, a jacket), and list every scene after that where it must
  appear.

## 5. Spoken intro and outro (optional)

- **Format:** 8–17 s each, with no music. ElevenLabs Eleven v4 voices plus ElevenLabs sound effects (ambience, a door
  burst, laughter).
- **Lines:** 4–5 short lines, each under 3 s, one per shot. Fit them to the band's personalities and set up the story
  (intro), or pay it off (outro).
- **Voices:** choose by accent and age from the Voice Library (audio-and-lyrics.md). One voice per character, kept
  for the whole video.
- **Two speakers per scene:** an 8 s scene holds two lines comfortably. Leave a 1–2 s action beat at the end.

## 6. Test scenes before the batch

Render 4 representative scenes first, one of each risky type, and review them before queuing the rest:
1. **A party scene with the whole band:** instruments leaking from sheets, the mic rule, clones.
2. **A stage scene:** the mic, playing, the composition match.
3. **A scene for a band member without the singer:** the vocal-free track, acting with lips closed.
4. **A spoken intro scene:** lip-sync to ElevenLabs lines.

## 7. Order of the batch

- **Order doesn't matter** for independent scenes; files are numbered per scene. Put scenes that don't depend on a
  pending decision first, so the GPU never waits on the user.
- **Re-rolls go at the end of the queue,** or in a second queue that starts when the first logs "queue done".
- **Continuation scenes** must render in timeline order (continuation-alternates.md).
