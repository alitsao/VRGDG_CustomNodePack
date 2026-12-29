<div align="center">

# Happy for a Minute: the whole music video in 3D

**The full 3D version, and the whole process from the song to the finished video.**

[3D video](https://cdn.jsdelivr.net/gh/vrgamegirl19/VRGDG_CustomNodePack@c0ee58d/demos/happy-for-a-minute-3d/happy_for_a_minute_3d.mp4) · [3D to finished video](#from-3d-to-the-finished-video) · [Reference pictures](#2-reference-pictures) · [The 3D people](#6-the-people-in-the-3d-video) · [One moment, four cameras](#7-one-moment-four-cameras) · [Singer-only face fix](#10-fixing-only-the-singers-face) · [Multi-person workflows](#make-your-own) · [Full process](#the-full-process) · [Tips](#if-you-try-this) · [Make your own](#make-your-own)

<a href="https://cdn.jsdelivr.net/gh/vrgamegirl19/VRGDG_CustomNodePack@c0ee58d/demos/happy-for-a-minute-3d/happy_for_a_minute_3d.mp4"><img src="happy_for_a_minute_3d.webp" width="100%" alt="The 3D version of the music video: simple colored figures in a 3D bowling alley"></a>

**[▶ Watch the full 3D video with the song (3:06)](https://cdn.jsdelivr.net/gh/vrgamegirl19/VRGDG_CustomNodePack@c0ee58d/demos/happy-for-a-minute-3d/happy_for_a_minute_3d.mp4)**

</div>

## From 3D to the finished video

<a href="https://cdn.jsdelivr.net/gh/vrgamegirl19/VRGDG_CustomNodePack@c0ee58d/demos/happy-for-a-minute-3d/3d_to_final.mp4"><img src="3d_to_final.webp" width="100%" alt="The same shots side by side: the 3D reference and the finished video"></a>

1. **3D reference for H3.** It has the camera, the cuts, where everybody stands, which way they face and who is holding what. There are no arms and no faces in it.
2. **Finished video.** The look comes from the reference pictures. The arms, hands, legs and dancing come from the prompt.

The two are lined up shot by shot here, because H3 sometimes cuts a little earlier or later than the reference.

## The full process

This is how I made *Happy for a Minute*, a 3:06 music video in a 90s bowling alley. It has a singer, three friends with their own looks, and a few strangers in the background. There are no start frames in it. Every scene is reference to video in ComfyUI with MiniMax H3.

The short version: my AI agents built the bowling alley in my 3D Director app and planned every shot in it. Each person is a simple doll in the colors of their real clothes, with a white nose that shows which way they face, and **no arms**. H3 gets the camera, the cuts and the positions from that 3D video, the looks from pictures, and every arm, hand and leg movement from the prompt.

It uses the same idea as [I Missed Me](../i-missed-me-3d/README.md), which had one girl alone in a roller rink. This time there are four people in the room, so the new parts are how H3 knows who is who, how to stop it from copying the 3D bodies, and how to fix only the singer's face in a group. You can do that in ComfyUI with the [multi-person Face Fix workflows](../../optional_nodes/face_fix/README.md#videos-with-more-than-one-person).

**Steps:** [1. Song and scenes](#1-song-and-scenes) · [2. Reference pictures](#2-reference-pictures) · [3. The 3D world](#3-the-3d-world) · [4. Telling the agent what I wanted](#4-telling-the-agent-what-i-wanted) · [5. The whole video in 3D](#5-the-whole-video-in-3d) · [6. The people in the 3D video](#6-the-people-in-the-3d-video) · [7. One moment, four cameras](#7-one-moment-four-cameras) · [8. The prompt](#8-the-prompt) · [9. Rendering](#9-rendering) · [10. Fixing only the singer's face](#10-fixing-only-the-singers-face) · [11. Reviewing](#11-reviewing) · [12. Finish](#12-finish)

### 1. Song and scenes

- Timed every word with ElevenLabs Scribe and lyric alignment, using only the vocal stem.
- Split the song into 18 scenes of 8 to 15 seconds, cut between the lines. That came to 66 shots, most of them 2 to 4 seconds long.
- The choruses come back to the same spot on the lanes. It gets bigger each time, and in the last one the lights go down for cosmic bowling.

### 2. Reference pictures

At most 6 per scene:

- her character sheet, with grey circles over the small faces so H3 doesn't copy a bad tiny face. One sheet has her boots, the other has the bowling shoes.
- a close-up picture of her face from three angles
- the friends
- one or two pictures of the bowling alley
- the props. When a scene needs two or three, they share one picture.

**Three friends in only two pictures:** I made sheets with two friends on them, June + Ruth, June + Cal and Cal + Ruth. A scene gets one pair, plus the third friend's own sheet. Never put the same person in two different sheets, or H3 can put that person in the room twice. The singer's face picture is the exception, and the prompt says it's the same woman.

Everybody who matters has a picture. Only the blurry strangers far in the back are described in words.

These are the pictures I used. Click a grid to see it bigger.

**The singer**

<a href="references/singer.jpg"><img src="references/singer.jpg" width="100%" alt="Character sheet with boots, character sheet with bowling shoes, and her face from three angles"></a>

**The friends**

<a href="references/friends.jpg"><img src="references/friends.jpg" width="100%" alt="Character sheets of June, Cal and Ruth, and the three sheets with two friends each"></a>

**The places**

<a href="references/places.jpg"><img src="references/places.jpg" width="100%" alt="The bowling alley in 360, the view to the entrance, the shoe counter, the snack bar, and two pictures with the cosmic lights on"></a>

**The props**

<a href="references/props.jpg"><img src="references/props.jpg" width="100%" alt="Bowling ball and shoes, ball return, chips, popcorn and soda, chip rack, popcorn machine and bowling bag"></a>

### 3. The 3D world

I made the 3D world with an early version of my **3D Director** app. It runs in the browser, and an AI agent builds the place in it for you. I had Astra build the bowling alley from the reference pictures. It has the twelve lanes, the ball returns, the seats, the shoe counter, the snack bar, the glass doors and a virtual camera. The app loads a shot list from a JSON file, places the cameras by itself and plays the whole video with the song.

I'm working on a tutorial that shows how to make your own 3D world with it.

There is a guide file next to it that explains the JSON format, the coordinates and the landmarks. That guide is what lets another agent write shots for it.

### 4. Telling the agent what I wanted

I didn't write a shot list for this one. I gave Claude Code the timed scenes, the lyrics and the 3D bowling alley, and asked it to come up with the shots: creative camera angles, her playing with things, and the friends in the background. Then I watched the result in 3D and said what I wanted changed (typos cleaned up):

- "She sits around too much. Let's move her around more and have her be at different parts of the place."
- "I saw a chip rack. Maybe she grabs a bag of chips and eats them?"
- "After she walks in, she needs to go to the shoe counter to get her bowling shoes."
- "Give each person their own color so H3 knows who is who."
- "Have her walk out the door, and the camera arcs around so we see her walk away."

The agent turned that into JSON. This is one shot, shortened. She walks up to Cal, pushes the ball into his arms and leaves:

```json
{
  "shot": "02",
  "name": "Here, you take it",
  "duration": 2.5,
  "camera":    {"position": [-1.35, 1.45, 0.4], "target": [-0.1, 1.2, 2.6], "lens": 33},
  "endCamera": {"position": [-0.9, 1.45, 0.3], "target": [0.0, 1.22, 2.4], "lens": 33},
  "path": [[0, -0.95, 2.75, 95], [0.55, -0.55, 2.75, 92], [1.05, -0.5, 2.7, 100], [2.5, -0.35, 1.4, 180]],
  "hold": [{"prop": "plum ball", "hand": "both", "to": 0.75}],
  "handheld": 0.5
}
```

Each point in the path is a time, a spot on the floor and the way she faces. `hold` says that she has the ball until 0.75 seconds. **I didn't move a camera by hand for anything.**

### 5. The whole video in 3D

You can watch it at the top of this page. It's the full song with all 66 shots.

- The first complete 3D video, with shots, camera moves and the song, took the agent about half an hour. The next version, with much more going on, took about 16 minutes.
- The camera has handheld sway in it, because H3 copies the camera movement it sees.
- I approved the story, the shots and the timing here. Changing a shot takes minutes in 3D. Changing it after rendering takes over half an hour per scene.

### 6. The people in the 3D video

This is the most important thing I learned on this video. **H3 copies how the 3D bodies move.** When my 3D people had arms, legs and a walk, the real people came out stiff, like robots. It didn't show in quick 2-step drafts. It only showed in the full 20-step render.

So the people in the 3D video have nothing to copy:

<img src="people_in_3d.jpg" width="100%" alt="The four 3D people: June in yellow and blue, the singer in red and black, Cal in green and black, Ruth in lavender and navy">

- **No arms, no hands, no face and no walking.** The legs are one solid piece. They slide from spot to spot and turn.
- **A white nose** shows which way they face.
- **Colors like their real clothes,** and their real hair shape. Everybody has different colors, and so does the room: orange for the snack bar, brown for the shoe counter, blue for the glass.
- **Things they hold float in front of them or at their side.** Without them, H3 forgets who has the ball.

Every scene is one clip, exactly as long as the scene, at 24 fps and shrunk to 640x352.

### 7. One moment, four cameras

In two scenes the shots first felt like separate events. She was eating chips, then it cut and she was suddenly doing something else. So I asked for it to work like a multi-camera TV show: **one continuous moment, and a cut only changes the camera angle.** Everybody stays where they are.

In this scene she eats a chip, throws the bag over her shoulder, pulls Ruth out of the chair, gets twirled and takes June's popcorn. The bag stays on the table where it landed.

<a href="https://cdn.jsdelivr.net/gh/vrgamegirl19/VRGDG_CustomNodePack@c0ee58d/demos/happy-for-a-minute-3d/one_moment_four_cameras.mp4"><img src="one_moment_four_cameras.webp" width="100%" alt="One scene in 3D and finished: chips, a dance with Ruth, a twirl and stolen popcorn, from four camera angles"></a>

This is easy in 3D, because you only animate the moment once and then put several cameras around it.

### 8. The prompt

The prompt has to tell H3 what the video is for, and who the dolls are:

```text
<Video 1> is a simple 3D planning video that was made to plan the camera work of this video [...]
The tip of the nose shows which way that person faces. Its flat colors are only labels:
the stand-in with yellow hair, a red upper body and a black skirt is the woman of <Picture 1>;
[...] the stand-in with short black hair, a green upper body and black legs is Cal of <Picture 4>;
[...] the black ball is the plum bowling ball of <Picture 6>; [...]
```

- `<Video 1>` provides only the camera movement, the angles, the cut times, where everybody is, which way they face and who has what.
- Each doll is replaced by the whole real person, with a real face, two arms with hands and two legs with feet. Whatever floats next to a doll is held in that person's real hands.
- **All movement is written in the shot, for every person you can see.** How they walk, where the weight is, what each hand does and how it holds the thing.
- **Everybody gets their own move.** If the prompt only says "they dance", they all dance the same way.
- Every sung line has its own start and end time. Only the singer sings.

This is how Cal takes the ball: "Cal wraps both forearms around the ball, his eyebrows go up, his knees give a little under the weight and his shoulders drop, then he hitches the ball up higher and shifts from one foot to the other."

### 9. Rendering

All of this ran on a 5090. There were no quick drafts in the final run.

1. **Pass 1:** Singularity ref2va Pruned v1.3 at 1280x704, 20 steps, with the 3D reference video. CodecOPSD with its LoRA and Spark Attention (20% keep) make it fast. No Self-Refine. About 14 minutes per scene.
2. **Pass 2:** 1.5x upscale with the H3 Causal Upsampler, then 4 steps at 0.30 denoise with the 8-step 768p Turbo LoRA, in 8-second windows with 1.6 seconds of overlap. No Spark Attention and no 3D video here. The result is 1920x1080. About 12.5 minutes per scene.
3. **Face fix:** about 6 minutes per scene.

That's about 33 minutes of rendering per scene. Most of it ran overnight. Claude checked every pass 1 against the 3D video before pass 2 started, and re-rendered the one that wasn't right.

### 10. Fixing only the singer's face

H3 gets blurry when a face is small in the picture, so I use a face fix that re-renders her face in a big 1024x1024 crop and puts it back. In this video there are up to four main faces in a shot, plus the strangers. The fix has to find the right one:

1. It finds every face in the shot and compares each one with the singer's face pictures. The one that looks like her is the singer.
2. It follows her with a smooth moving crop. The other faces are marked so they stay untouched.
3. H3 re-renders the crop with her character sheet, her face picture and the song, so the lips stay in sync.
4. Only her head goes back into the normal pass 2, with the edges feathered and the colors and sharpness matched.
5. I get a check picture for every shot: yellow is the singer, blue is everybody else. In a few shots the tracker picked the wrong person or lost her in a turn, and the agent corrected those by hand.

<img src="face_fix_tracking.jpg" width="100%" alt="A shot with four people. A yellow square is around the singer's head, blue squares are around the other faces">

<a href="https://cdn.jsdelivr.net/gh/vrgamegirl19/VRGDG_CustomNodePack@c0ee58d/demos/happy-for-a-minute-3d/face_fix_singer_only.mp4"><img src="face_fix_singer_only.webp" width="100%" alt="Two group shots, normal pass 2 on the left and with the face fix on the right, first the full shot and then zoomed in on the singer"></a>

**You can do this with the [multi-person MiniMax H3 Face Fix workflows](../../optional_nodes/face_fix/README.md#videos-with-more-than-one-person).** They fix one person you choose per run. Load that person's character sheet in **PICTURE 1** and their face close-ups in **PICTURE 2**. The **CHECK** picture shows the selected face in yellow and the others in blue. If it picks the wrong person, use the face letter from the check picture in `pick_person` (for example, `2=B`) and run again. The [multi-person video tutorial](../../optional_nodes/face_fix/README.md#more-than-one-person) walks through the setup and corrections.

### 11. Reviewing

I asked for a web page with every finished scene on it and a note box under each one. I watch, type what I want changed and press submit, and the agent gets all my notes at once. That's how the chip scene and the ending got redone in the morning, starting with the 3D.

### 12. Finish

Both videos, normal and with the face fix, came out already joined with the full song, so I can line them up in an editor and use the better one for every shot.

## How long it took

About **4 to 5 hours of my own time** and **just under 10 hours of rendering**, most of it overnight. This doesn't include making the song, the final edit, or a first round of renders that I threw away because the people moved like the 3D figures.

**My own time**, estimated from the times of my chat messages:

| What I did | About |
|---|---|
| The idea and picking the place | 25 minutes |
| Reference pictures, files and directing the 3D video | 2 hours |
| Working out how the 3D people should look | 45 minutes |
| Final review and redoing two scenes | 1 to 1.5 hours |

**Rendering on a 5090**, from the render log, all 18 scenes:

| Step | Total | Per scene |
|---|---|---|
| Pass 1 | 4.3 hours | 14 minutes |
| Pass 2 | 3.8 hours | 12.5 minutes |
| Face fix | 1.7 hours | 6 minutes |
| **Together** | **9.8 hours** | **33 minutes** |

## If you try this

- Keep the 3D people simple: colors, a nose, no arms.
- Write every arm, hand and leg movement in the prompt, for everybody in the shot.
- Test the look with a full 20-step render. Quick drafts hide the stiffness.
- Give every person and every part of the room its own color, and say in the prompt what each color is.
- If two similar things get picked up in one shot, like two bowling balls, do it in two clearly different spots. Otherwise H3 turns them into the same thing.
- Plan a scene as one moment and let the cuts change only the camera.
- Fix the shots in 3D, before you spend any time rendering.

## Make your own

- **[Multi-person 2 Pass + Face Fix](../../optional_nodes/face_fix/README.md#videos-with-more-than-one-person)** for choosing whose face to fix in group shots. Pick [HQ](../../optional_nodes/face_fix/workflows/VRGDG_H3_2Pass_FaceFix_HQ_MultiPerson.json) or [LowVRAM](../../optional_nodes/face_fix/workflows/VRGDG_H3_2Pass_FaceFix_LowVRAM_MultiPerson.json).
- **[One-person 2 Pass + Face Fix](../../optional_nodes/face_fix/README.md#pick-a-workflow)** for scenes with one person. Both the one-person and multi-person workflows make a scene from your pictures, a song and a prompt.
- **[90s Vibe FX](../../optional_nodes/PostProcessScripts/README.md):** a film look for any finished video.
- **[I Missed Me](../i-missed-me-3d/README.md):** the full process of the first video made this way.
- **[Video Builder](https://github.com/vrgamegirl19/comfyui-vrgamedevgirl):** for full-length music videos, with automated scene generation, timing and stitching.

The 3D world was made with an early version of my 3D Director app. It's still a work in progress and isn't part of this pack yet. A tutorial is on the way.
