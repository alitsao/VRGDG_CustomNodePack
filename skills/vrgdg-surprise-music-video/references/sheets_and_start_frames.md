# H3 Image: the character sheet and the start frames

Everything goes in `WORK/frames.json`. Words in <angle brackets> below are slots to fill fresh for this video.

```json
{"blocks": {"SHEET": "...", "WORLD": "...", "LIGHT": "...", "CLIP": "..."},
 "frames": {"9001": {"note": "sheet, first try", "refs": [], "seed": 123, "prompt": "..."},
            "101":  {"note": "short idea, shown on the picking page", "refs": ["<full path of the picked sheet>"], "seed": 124, "prompt": "{SHEET}... {CLIP}"}}}
```

Settings are built in (8 steps, euler / beta, CFG 1, Seedream 0.3 + Image Enhancer 1.0, 5472x3072 down to 1920x1080).
One picture per prompt. Another seed of the same words fails the same way: **change the words**. For a small change keep the seed.

## The look

Build her from this song and story: what kind of person is in this situation, what did she put on, what has the day done
to it. Unless the user decides otherwise: 25, no facial piercings. Choose things a video model can keep: a hair colour and
shape that reads from behind, one strong top, clear legs and shoes (they carry many first pictures), 2 or 3 pieces of hand
jewelry, one nail colour and length. Plain colour words for eyes. Compare with the past projects list and change whatever comes close.

Write this as one fixed paragraph and reuse it word for word.

## The sheet (ids 9001...)

Four parts on one plain grey background, the layout this method was approved with:

```
subject_definitions:
<Subject 1> is <a woman, 25, role in this story>: <face shape and features, skin, eyes, hair, makeup>. She wears <every garment from top to shoes>. On her hands: <rings by hand and finger, bracelets, nail length and colour>. <build>. There are no source pictures; she is created from this description.

summary:
A wide, realistic character reference sheet of <Subject 1> on a plain neutral grey studio background: a large close-up of her face at the left, a waist-up side view, a full-body front view, and at the right edge two close-ups of her hands, one above the other.

retention_analysis:
Her hair, body proportions, outfit, jewelry and nails are identical in every view. Her face is shown only in the large close-up at the left.

detailed_description:
One clean sheet with four clearly separated areas side by side. Far left, the largest: her head and bare-to-the-collar shoulders from the front, calm neutral expression, looking into the lens. Second: waist-up, her body turned to the side, one arm relaxed in front so the hand and sleeve are visible. Third: full body from the front, head to shoes, standing straight, arms relaxed at the sides, both feet visible. Right edge: her right hand from above with the fingers spread and, below it, her left hand the same way, each with five fingers, showing the rings and the nails. In the second and third views her face is completely covered by a solid flat grey circle, the same grey as the background, so only the face at the left is visible. She is the only person in the image. Clear, even, soft studio lighting from the front with gentle shadows, true-to-life skin texture, sharp focus, a realistic photograph.
```

Reject and reword: missing grey circles, a second face, wrong or missing garments, a garment turned into another cut, rings
on other fingers than described, six or four fingers, long nails when short were asked, plastic skin. If the four areas keep
failing, drop the hand close-ups and use three equal panels (face, waist-up, full body); that layout is proven.
After choosing, **correct the text to match the picture**, not the other way round.

## Start frames: what made them good

They look like paused frames from a clip, not photographs of a model:

- **The place and a detail come first, the singer second.** Her hand on something, boots and legs, her back, hair over a
  shoulder, a figure cut off by the edge. Her face is usually out of the picture; the video finds it. A few frames may show
  her face when the idea needs it, never as a posed portrait.
- The moment is in the middle of an action: about to push, pull, step, let go. Then the video has somewhere to go.
- The camera has a real position: on the floor, on a counter, behind a doorpost, close behind her shoulder. Something large
  and out of focus in the foreground. Handheld, slightly tilted.
- The world tells the story: used, untidy, specific things in believable places.
- One believable light with a named source and direction, hard or soft, and real shadow elsewhere.

### Shape of a start frame prompt

```
Picture 1 is the character sheet of the woman. Use it only for <the parts visible in this picture, each named: her hands and rings, her sleeve, her shoes ...>.
The setting is <this spot: size, walls, floor, main objects, materials, state>. <time of day, what happened here>.
A candid, handheld shot, slightly tilted. The camera is <exact place and height>, looking <direction>.
<Foreground thing, large and out of focus>. <The sharp main thing: which part of her, from which edge it comes in, what it touches, how it is cut off>. <What is behind, softer>.
She has one hand with five relaxed fingers.   <- whenever a hand is seen; say "two hands, each with five fingers" for two
The only light is <source, side, quality, what it falls on>. The rest is in deep, natural shadow.
A single frame from a handheld music video clip with natural texture and true-to-life color.
```

- **Name only what is in the picture.** Naming boots in a waist-up shot pulls the camera back; naming the face puts it in.
- Every place is **text only and new**. No location pictures, no earlier frame as a reference: they copied the old camera view,
  broke railings and pasted people in front of a backdrop. Don't mention a second doorway or room you don't need.
- Give rooms a real size ("full-size", what fits in them). "Small room" makes a closet with a giant in it.
- "She looks at", "face" and "eyes" only when the face is really wanted.
- Other people, only if the story needs them: each one a whole believable body or cut off by the edge or by furniture that can
  really hide it, the face hidden by something solid, looking nothing like her. Say how many people are in the image.
- Never a first-person view of her own feet or hands: the video reads them as the camera operator's.
- Show things the video must change already in their first state: a door that will open wider must already be open in the frame.
- Screens, mirrors and glass: describe what is seen in them or leave them out.

## Reviewing (Claude does this, for every picture)

Open each one, then `frames.py grid` them all, and neighbours in groups. Redo when you see:
- hands: count, thumb side, joints; an arm that belongs to nobody; three legs; a body part without a body
- the sheet: garments, rings, nails, hair, one shoulder or two
- scale and gravity: giants, floating things, furniture too tall, stairs or rails that lead nowhere
- a stranger who looks like her, a clone, a visible face that should be hidden, a camera person
- a staged or catalogue look: centred, looking into the lens, everything tidy, light from everywhere
- people who stand in front of the place instead of in it; a backdrop that repeats another frame
- light that contradicts its source or the scene before
- two neighbouring scenes with the same idea, body part, distance or angle
- fake text on labels and signs

Ask the last question aloud: would someone stop scrolling for this frame, and does it make you want to see her face?
If not, the idea is weak, and a new idea beats new words.

The finished pick goes into `plan.json` as `"frame"`. Frames are 1920x1080; the render trims 12 pixels at top and bottom.
