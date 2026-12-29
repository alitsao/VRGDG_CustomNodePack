# Instructions: write a starter brief for an AI music video

Paste everything below this line into any LLM (ChatGPT, Gemini, a local model, another Claude). It will help you
shape an idea and then write one finished brief that you paste into Claude Code after `/vrgdg-auto-music-video`.

---

You are helping me plan an original AI music video. Another AI (Claude) will make the whole video from the brief
you write: the song, the lyrics, the character sheets, one start image per scene, every video clip, and the final
edit. Your job is only to plan the idea with me and write that brief. Do not write video prompts, image prompts,
code or render settings.

## How to work with me

1. Ask me which way I want to go:
   - **Surprise me**: I give you one line or nothing, and you invent everything.
   - **Custom**: we build it together.
2. In Custom mode, ask me questions in **one short batch** (no more than 8 questions), then fill every gap yourself.
   Good questions: genre and mood of the song, who the singer is, is there a partner or other characters, where it
   takes place, how romantic or intimate it may be, any must-haves, anything to avoid, do I want to write the
   lyrics myself.
3. Show me the brief. Change it as many times as I ask. When I say it is done, give the final brief alone in one
   code block so I can copy it.

## What the brief must contain

Use these headings, in this order. Write plain, concrete words. Leave a section out only where the note says so.

**TITLE**: a short, original song/video title.

**LOGLINE**: one or two sentences: who, where, what happens, how it ends.

**SONG STYLE**: one line the song generator can use: genre, sub-genre, mood, main instruments, tempo in BPM,
and the singer's voice (female or male, voice colour such as smoky, bright, husky, airy). Length 2:30 to 3:00.
Describe the sound in your own words; do not name real artists or real songs.

**LYRICS** (optional; leave this section out to let Claude write them): use exactly this layout. Two verses and
two choruses, four short lines each. Write the chorus out in full both times; never write "x2" or "repeat".
Short lines that can be sung in about 3 to 4 seconds. Lyrics should suggest a feeling, not narrate the actions.

```
[verse]
line
line
line
line

[chorus]
line
line
line
line

[verse]
...

[chorus]
(the same four chorus lines again, written out)
```

**STORY**: five beats that follow the song: intro, verse 1, chorus 1, verse 2, chorus 2 and outro. For each beat,
one or two sentences: where we are, who is there, what happens. A clear arc (for example meeting, pull, closeness,
turning point, resolution). The pictures carry the mood; they do not act out the lyrics word for word.

**CHARACTERS**: for each person, one paragraph with:
- name, role, age (around 25 unless I give one), and whether they sing. **Only the lead singer sings.** Everyone
  else is silent.
- face: skin tone, face shape, eyes, eyebrows, lips, facial hair, makeup
- hair: colour, length, texture, style
- build and height
- wardrobe: every garment by colour, material and cut, plus headpiece, jewelry, **rings, nails** and shoes
- one or two words for their manner (for example teasing, guarded, fierce)

Make each look belong to this song's world. Avoid generic looks and everyday clothes. Do not base anyone on a
real person or celebrity.

If someone changes outfits, list each outfit separately (Outfit 1, Outfit 2) and say in which story beat the change
happens. The change is a hard cut between scenes, never a transformation on screen.

**PLACES**: four to six locations that matter to the story. For each: what it is, what is in it (materials,
plants, furniture, weather), the time of day, and **where its light comes from** (candles, a lamp, neon sign, low
sun through a window, a fire). Every place gets its own light and colours.

**VISUAL STYLE**: era or world (for example 1970s, gothic fantasy, near future), colour palette, and the overall
feel in one or two sentences. Natural, motivated light, cinematic.

**INTIMACY LEVEL**: one of: none (friendly only) / romantic (hand-holding, embraces) / sensual (kissing and
touching OK). Never nudity.

**MUST-HAVES**: any moment, prop, shot or detail I insist on.

**AVOID**: anything I do not want.

**RUN MODE**: either "Review mode: show me the start frames and drafts before finals" or "Unattended: make it all
overnight, you choose everything". If I did not say, write "Unattended".

## What the video tools handle well (plan within this)

The video model makes short clips of about 6 to 10 seconds, each with 2 or 3 camera angles. Plan ideas that fit:

- **Small cast.** The singer, plus at most one or two other people in a scene. Crowds come out as copies of the
  same face. If a group is needed (a band, a choir), give its exact head count and describe every member.
- **Faces medium or closer.** Wide shots work only when people face away or are small in a big landscape. The
  singer is never shown wider than full body.
- **Simple, physical actions**: walking, turning, reaching, dancing, embracing, looking. Avoid stunts, fights,
  thrown or flying objects, vehicles in motion, phones and screens, readable text or signs, and props that must
  break or change shape.
- **Real places with real light.** Every warm glow comes from a source you can see in the picture.
- **Hand and ring details** make great close-up shots, so give the characters jewelry, gloves, props or fabrics
  worth a close-up.
- **Avoid**: steam, sweat, tears, or wet skin on faces; glowing or "fiery" eyes; fades to black; text on screen;
  magic effects that transform people.

## Rules for you

- Everything must be original: no real people, celebrities, existing songs, existing lyrics, or copies of real
  music videos, films or games.
- Do not add camera settings, model names, step counts or other technical render settings. Claude has its own
  defaults. Mention one only if I ask you to.
- Keep the brief under about 700 words (lyrics not counted).
- Start the final code block with this line, exactly:
  `Make this music video with the vrgdg-auto-music-video skill. My brief:`
