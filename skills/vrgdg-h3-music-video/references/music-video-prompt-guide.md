# MiniMax H3 prompting for music videos

Start with the cut you want in the finished video. Decide which performer or action gets the beat, what the viewer should see before and after it, and which input supplies each piece. These techniques come from completed music video edits. The examples use original sample characters and lyrics.

## Choose the opening by mode

| Mode | What H3 receives | What to write in shot 1 |
| --- | --- | --- |
| **Reference to Video** (`reference_to_video`) | Ordered references for identity, wardrobe, instruments, props and locations. `<Picture 1>` is the first reference in that order. | Describe the opening view in prose. Name the camera height, framing, screen positions, state of the action, and visible landmarks. H3 generates the opening. The reference images supply the things in the scene. |
| **Image to Video + Ref Images** (`image_reference_to_video`) | An approved start frame and additional references. In the Builder setup that reserves the first image for the start frame, the opening is `<Picture 1>` and the mapped references follow. | Anchor shot 1 to the actual start frame. Describe the composition already present and the first action from that pose. Bind the additional references separately so identities and details survive changes in angle. |

Check the actual image order and labels of each scene. Some graphs connect the start frame to a separate input and number the reference cards independently. Other Builder paths use `<Subject N>` labels or compile named IDs into `<Picture N>`. Use the labels emitted by the workflow. For the six-section format and Builder assembly details, see [Writing the MiniMax H3 prompts](prompt-writing.md).

### Set up the references

- For Ref2V, use a location plate for spatial anchors and individual sheets for featured performers. Place each person inside the location in the prompt. A named shelf, doorway or light behind a performer gives a close-up somewhere to happen.
- For Image to Video + Ref Images, compose the opening still for the first camera position and story beat. Put important props where they belong in that still. Supply the identity sheet of someone whose face is turned away in the opening but will be revealed. Use the sheet for the costume worn in that scene.
- Give each visible performer one identity source where possible. Keep group and individual cards from duplicating the same face in one take. For a tightly coordinated group, a single well-composed group opening can carry their spacing.
- Use an extra composition guide for a later angle when that view needs visual help. Assign it to the shot it serves. Start an uninterrupted move with the opening and identity references, then add guidance only if a particular failure calls for it. Competing mid-shot and end images can introduce a morph or an unintended cut. Use a timed guide when the graph supports it and a specific pose needs to land at a specific point.

## Direct the shot in physical terms

1. **Write the first visible moment.** Name the subject and framing, what is already touching or moving, where the person looks, and what gives the shot depth. A guitar insert can begin with the pick already above the strings. A singer can already have a hand on the stand, with the grille below the lip.
2. **Give the beat one readable action.** Write what the performer does with eyes, hands or weight. A pause, a tightening grip, or a look that moves from a partner to the lens can carry more than several gestures or a string of emotion words. Use a physical action with a clear finish for a prop insert.
3. **Describe the camera by what moves through frame.** State its starting side and height, what crosses the foreground, and the framing where it settles. For a lateral dolly, hold the face at the same size while nearer objects slide faster than the background. For a reveal, place the subject just beyond the edge and say where the reveal lands. Use motivated handheld movement when it suits the video, such as a small overshoot followed by a settle.
4. **Carry specific facts through the cut.** Keep the same hand on the prop, the same screen side, eyeline, lighting direction and stage mark when the action continues. Open the incoming shot in the outgoing action. For a deliberate match cut, design the outgoing object and incoming object to occupy the same position and scale, then confirm the match on the rendered frames.

Choose a framing for what must read. A visible lyric needs readable eyes and mouth. An instrument break can use a hand insert or an overhead view. A wide can establish the stage or show the full band when the arrangement calls for it. Hold a single shot when the action needs time to resolve. For an awkward action, a cut on the beat to a clearly composed result can read better than asking one clip to perform every intermediate movement.

## Let the song determine the coverage

- **Plan from the master.** Mark word starts, sustained releases, instrumental attacks, gaps and downbeats. Record master time and render-local time. Include preroll in local cue and cut times when it is already in the supplied render WAV. For example, with 24 frames of preroll at 24 fps, an event half a second into the visible edit lands at 1.5 seconds in the render.
- **Route audio by what the viewer sees.** Use the aligned lead for visible singing, the relevant stem for a featured player, and the appropriate combination for visible ensemble performance. Use a vocal-free or silent guide for a silent reaction or narrative insert where a lyric would drive the wrong face. Keep the original master continuous across those shots in the edit.
- **Write the phrase the performer actually sings in that shot.** Use the scene-local start and release, the supplied lyric spelling, and short delivery tags. Put words inside `<d>…</d>` and use `<i>…</i>` for a real stress. Name silent performers individually and give them a visible listening action. Check held vowels and overlapping singers against the stems before moving a cut.
- **Separate coverage when it helps.** A drum attack, a reaction, or a close-up can be its own source take with overlap for the cut. Put exact beat and frame decisions into the edit. Review the rendered cut, the contact and the words before deciding where to splice.

## Worked example for Reference to Video

An eight-second performance. `<Picture 1>` supplies the lead singer’s identity and wardrobe. `<Picture 2>` supplies the drummer and kit. `<Picture 3>` supplies the room. The render guide carries lead vocal until 3 seconds and drums during the insert. The finished edit uses the master mix. This is the assembled shot body.

```text
detailed_description:
[Shot 1] Eye-level medium two-shot in the rehearsal room from <Picture 3>. Mina from <Picture 1> is at screen left beside the floor lamp, her right hand on the microphone stand. Theo from <Picture 2> sits behind her at screen right at his drum kit, eyes on the ride cymbal and lips at rest. The camera tracks a short distance to the right. A chair back crosses the foreground while Mina's face stays the same size. She glances toward Theo on the last word and keeps her hand on the stand. Mina sings in sync with the vocals in <Audio 1> from 0.50 s to 2.85 s, <d>[English, tense, rising, singing] Keep the <i>light</i> on</d>.

[Shot 2] At 00:03.000, hard cut to rim height on Theo from <Picture 2>. His right stick is already dropping toward the same cymbal. It strikes on the beat and rebounds. The camera tilts with the stick, then holds on the vibrating rim with the floor lamp soft behind the kit.
```

## Worked example for Image to Video + Ref Images

An eight-second scene with an approved opening of a singer at a workbench. Here the Builder uses `<Picture 1>` for the start frame and `<Picture 2>` for the singer’s identity and wardrobe. This is the assembled shot body. When the workflow inserts the opening anchor or shot headers itself, supply the corresponding shot prose.

```text
detailed_description:
[Shot 1] The shot begins exactly from <Picture 1>. <Picture 2> is the character sheet of Jo, with a short curly bob, a blue work shirt and a silver ring on her right index finger. Jo is already seated at the workbench in the opening, facing left. Her right thumb rests on the latch of a small tin box. Hold the three-quarter medium framing as she draws a breath and lowers her gaze to the latch. Jo sings in sync with the vocals in <Audio 1> from 0.35 s to 2.75 s, <d>[English, quiet, resolved, singing] I can <i>open</i> it now</d>.

[Shot 2] At 00:03.000, hard cut to the same right hand from bench height. Her thumb is still on the latch and the ring catches the same light from the left. She lifts the latch once and holds it up. Focus moves from the latch to her reflection in the tin lid.

[Shot 3] At 00:05.000, cut to a closer view from the same side of the bench. Jo from <Picture 2> looks up from the box, her hand still holding the latch open below frame. Her brow softens. Jo sings in sync with the vocals in <Audio 1> from 5.25 s to 7.35 s, <d>[English, relieved, singing] Leave it in the <i>light</i></d>.
```

## Change the part that failed

| What you see in the take | What to change |
| --- | --- |
| The picture looks like a zoom when you asked for a track. | Give a fixed camera-to-face distance and a nearby object that moves laterally against an identifiable far background. |
| A second face appears, or identity changes on the reverse. | Check active cards for overlap and use the correct sheet for the face shown on the reverse. In Image to Video + Ref Images, check who is already present in the opening. |
| A listener mouths the lead line. | Check the local vocal guide, including its head and tail. Remove the off-screen lead from that guide where needed and give the visible listener a specific quiet action. |
| The mic covers the lips or a grip changes. | Set the mic height and resting hand in the opening when the mode has one. In Ref2V, define the relationship in the first shot. Carry the grip and lip clearance through the cut. Check the result in motion. |
| A continuous shot stutters or morphs at a guide change. | Simplify the conditioning to the needed identities and opening, if the mode uses one. Describe a continuous path with a clear endpoint. If the next action requires another composition, give it a deliberate cut. |
| The impact or internal cut lands early. | Check the nearby frames against the source stem and cut plan. Keep the good coverage. If timing is essential, render a focused replacement or make the cut from overlapping takes in the edit. |

Before rendering, read the assembled prompt with the ordered images and local audio. Check that each timed cue fits its shot and that the last action has time to finish. After the draft, inspect actual motion around cuts, mouth visibility, hand contact, prop continuity and the intended performance beat. Where the workflow uses a quick draft followed by production and refinement passes, recheck the selected shot after each pass. Timing and framing can shift even when the creative inputs are reused.
