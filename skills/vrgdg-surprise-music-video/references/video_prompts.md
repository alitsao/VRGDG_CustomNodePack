# MiniMax H3 video prompts

One text file per scene version: `WORK/video_prompts/sNN_vV.txt`. Run `timing.py WORK cues N` first. Slots are in <angle brackets>;
fill them fresh, never from an old project.

## The form (six sections, always in this order)

```
subject_definitions:
<Picture 1> is the character sheet of the woman, the only person whose face is seen in the video: <the fixed look paragraph, with "short fingernails with ..." style nail wording>. Keep her face, hair and outfit exactly as in <Picture 1>. The plain grey circles on the sheet only cover her face in the smaller views.
The supplied opening is <what the start frame really shows: the spot, which part of her, what she touches, the things around, the light>.

summary:
<Two or three> shots, <one hard cut / two hard cuts>. The woman from <Picture 1> is the only person in the video. <What happens, start to end, in one or two sentences.>

retention_analysis:
The same <spot with its few fixed things>, the same <light>, and the same outfit in every shot<, one garment detail that tends to drift>. <Fixed sides: what is always on the left, what on the right.> The camera is handheld by someone standing close to her, calm and steady, with small natural sways.

detailed_description:
[Shot 1] 00:00.000. Begin exactly from the supplied opening. <The movement that was about to happen. How the camera travels from the detail to her face, or stays on the detail.> <Singing block if she sings.>

[Shot 2] 00:0S.mmm. HARD CUT to a handheld <distance> shot of <her / her hand / ...>, <camera side and height>, picking up exactly where shot 1 ended. <One clear action, then its end.> <Singing block.>

overall_soundscape:
The supplied song plays, <its instruments> with a woman's lead vocal.

non_diegetic_music:
The supplied song.
```

This graph supplies the opening through a separate input. `<Picture 1>` names the first reference card, which is the character sheet in this form. A prop picture is `<Picture 2>`, gets its own line in subject_definitions, and goes in `"props"`.
Use a prop picture only for an object H3 does not know and the sheet does not show.

**Singing block** (every singing shot has its own, with scene-relative times from `cues`):

```
She looks at the camera and sings with passion in full voice, her mouth moving in sync with the vocals. She sings in sync with the vocals in the song from 1.2 s to 3.9 s, <d>[English, <feeling>, <feeling>, singing] <the sung words></d>.
```

- Vocals over a shot where her face is not seen: `Her vocals in the song continue from A s to B s while <what we see>, <d>[...] words</d>.`
- **Held notes.** Word times give only the start of a long word. `cues` prints HELD and how long the voice lasts. Write it:
  `and holds the last word as one long, steady note from A s to B s, <d>[English, <feeling>, singing one long held note] <the word></d>`.
  When it lasts to the end of the scene, also add `"hold": [A, B, C]` (a steady piece of that vowel from A to B, repeated from C) and
  `"extra": 0.75`: the scene is rendered past its end while she still sings, and trimmed. That is what finally kept her mouth singing to the last frame.
- **Silent parts.** Write `Her lips are closed` once, in an instrumental shot with her face. If a held word or backing voice still sounds
  there, hide her mouth (her back, hands, the thing she holds) or take the voice out of the lip audio with `"mute": [[A, B]]`. The heard song stays whole.

## Shots and camera

- 1 to 3 shots in about 10 s, none under 2 s. Two good shots beat three rushed ones. Take cut times from the safe cuts list: on a beat, never inside a word.
- Go from detail to face. Shot 1 moves off the start frame within the first second, and the camera swings, tilts or follows to her face
  at **her own eye level** in a medium close shot. Then a new distance or side after the cut. Looking up at her shows ceilings and makes a giant.
- Singing faces: medium or close. Far away the face breaks. Full-length views are for her back or for moments without singing.
- A cut must be felt: another distance, side or subject, with "picking up exactly where shot 1 ended" and the same pose, place and hands.
- The camera follows actions: behind her boots, around a post, backing down ahead of her, focus moving from a near thing to her face.
  Name who holds it only as "someone standing close to her". State moves as something that happens, with a start and an end.
- Sides matter. Say what stays left and right in retention_analysis, or the room flips after a cut.

## Action that works

- One action a shot, small and physical, in the order it happens: hand, object, result, look. Say which hand. Say where the thing ends up.
- The start frame fixes the first state. **What must open, opens in shot 1**, from the state in the frame; later shots show it already open and still.
  A new shot of a hand opening a door always starts with the door shut, whatever the text says.
- In and out of the mouth, taking a hat on and off, strings, tape, lace: several small morphs. Keep such things short and large in the picture, or show only the result.
- Things that go wrong: thrown or falling confetti, elastic strings, hopping or climbing over people, drinking while singing, hands that
  change grip at once, an object that must vanish, a reflection that has to match, fast kicks (a red smear instead of the object).
- Energy through bigger movement and quicker steps, not through laughing or grinning words.
- Give the last second something: she holds the look, walks out of the frame, or the camera stays on what she left. A wave or gesture at
  the end starts at least 2 s before the end.

## Wording

- **Only what is there.** Positive words; "no", "never" and "without" bring the thing in. Leave out what is not in the picture.
- Singing wording stays as above. Words about the mouth opening wide or the jaw make it grotesque.
- No quote marks round lyrics, no fades or darkening, no style or colour sermon (the frame carries the look), no "wet", no figurative eyes.
- Small parts of the look that drift (nails, rings, one bare shoulder) get a few plain words, once. A picture of them as another reference made it worse.
- Name the same thing with the same words in every shot.

## Judging a draft

Look at `draft_sheet.jpg` (4 pictures a second) and `draft_end.jpg` (the last 1.5 s), then answer:
1. Does it start on the start frame and move at once?
2. Is every cut there, at its time, with place, pose, sides, light and open or shut things continuing?
3. Mouth: singing during every sung word, still singing on held notes until the voice ends, closed in silence? (Sheets show the shape only: say that sync was judged from pictures, the user hears it.)
4. Hands, limbs, number of people, scale, things that melt, appear, vanish or swap hands.
5. Face, hair, outfit, rings, nails against the sheet.
6. Is it alive? If she only stands there, the idea needs an action.

Fix the cause, not the symptom: reword the action, move the cut, split or merge shots, pick another start frame. After two failed wordings of the
same thing, change the staging so the problem cannot happen. Report small flaws, don't chase them: 2-step drafts are soft in hands, nails,
fabric patterns and hair, and some of that comes back at 25 steps. The wrong action, cut or continuity does not.
