<div align="center">

# Face Fix for MiniMax H3

**Sharp, natural faces in wide shots. Built into a ready-to-run 2 pass workflow.**

[Video tutorials](#video-tutorials) · [Demos](#demos) · [Workflows](#pick-a-workflow) · [Quick start](#quick-start) · [How it works](#how-it-works) · [Several people](#videos-with-more-than-one-person) · [Limits](#when-to-use-the-normal-version) · [Repair a finished video](#repair-a-video-you-already-have)

<a href="https://cdn.jsdelivr.net/gh/vrgamegirl19/VRGDG_CustomNodePack@d495c1c/optional_nodes/face_fix/demo/rink_booth.mp4"><img src="demo/rink_booth.webp" width="100%" alt="A singer on roller skates far from the camera. Left: the normal pass 2, with a smeared face. Right: the same shot with the face fix, with a clear face."></a>

<sub>Left: normal pass 2. Right: with face fix. <a href="https://cdn.jsdelivr.net/gh/vrgamegirl19/VRGDG_CustomNodePack@d495c1c/optional_nodes/face_fix/demo/rink_booth.mp4">Watch with sound</a></sub>

</div>

When a person is far from the camera, their face gets very few pixels, and the video model can't draw it well. The face fix cuts out the face, lets H3 work on it at 1024 x 1024, and puts it back into the shot.

**Every run saves both videos,** the normal one and the face-fixed one, with the same length and timing. You can pick the better version shot by shot.

## Video tutorials

### One person

A full walkthrough of the HQ workflow: what to install, how to fill in every input, what each pass does, and how to check the result. The LowVRAM workflow works the same way.

<a href="https://cdn.jsdelivr.net/gh/vrgamegirl19/VRGDG_CustomNodePack@08a257c/optional_nodes/face_fix/demo/tutorial.mp4"><img src="demo/tutorial.webp" width="100%" alt="Preview of the tutorial: a before and after of a face, the workflow in ComfyUI, and the normal and face fix videos side by side"></a>

**[▶ Watch the full tutorial with sound (6:08)](https://cdn.jsdelivr.net/gh/vrgamegirl19/VRGDG_CustomNodePack@08a257c/optional_nodes/face_fix/demo/tutorial.mp4)**

### More than one person

How to fix the right face when several people are in the video: which pictures to load, how to check who it picked, and what to type in `pick_person`, `others_say` and `skip_shots`. It also shows which steps run again when you change something.

<a href="https://cdn.jsdelivr.net/gh/vrgamegirl19/VRGDG_CustomNodePack@89f7ce0/optional_nodes/face_fix/demo/tutorial_multi_person.mp4"><img src="demo/tutorial_multi_person.webp" width="100%" alt="Preview of the tutorial: the old workflow follows the wrong person, the new one finds the singer, the check picture with letters, and pick_person set to 2=B"></a>

**[▶ Watch the full tutorial with sound (8:29)](https://cdn.jsdelivr.net/gh/vrgamegirl19/VRGDG_CustomNodePack@89f7ce0/optional_nodes/face_fix/demo/tutorial_multi_person.mp4)**

## Demos

Each demo plays the full shot, zooms in on the face, then repeats the zoom at half speed. **Click a demo to watch it in full quality with sound.**

### From a finished music video

These shots are from *I Missed Me*, made with the same face fix settings that are in both workflows.

<a href="https://cdn.jsdelivr.net/gh/vrgamegirl19/VRGDG_CustomNodePack@d495c1c/optional_nodes/face_fix/demo/rink_floor.mp4"><img src="demo/rink_floor.webp" width="100%" alt="Side by side: the singer skates toward the camera"></a>

<a href="https://cdn.jsdelivr.net/gh/vrgamegirl19/VRGDG_CustomNodePack@d495c1c/optional_nodes/face_fix/demo/rink_mural.mp4"><img src="demo/rink_mural.webp" width="100%" alt="Side by side: the singer skates past a painted mural"></a>

<a href="https://cdn.jsdelivr.net/gh/vrgamegirl19/VRGDG_CustomNodePack@d495c1c/optional_nodes/face_fix/demo/rink_chorus.mp4"><img src="demo/rink_chorus.webp" width="100%" alt="Side by side: the singer sings the chorus in front of the DJ booth"></a>

### HQ workflow

One run of the shared HQ workflow, with no edits afterwards.

<a href="https://cdn.jsdelivr.net/gh/vrgamegirl19/VRGDG_CustomNodePack@d495c1c/optional_nodes/face_fix/demo/test_hq.mp4"><img src="demo/test_hq.webp" width="100%" alt="Side by side: HQ workflow, a woman walks through a sunroom with balloons"></a>

### Low VRAM workflow

One run of the shared LowVRAM workflow, with no edits afterwards. In the normal version her mouth stays shut. With the face fix she sings the line.

<a href="https://cdn.jsdelivr.net/gh/vrgamegirl19/VRGDG_CustomNodePack@d495c1c/optional_nodes/face_fix/demo/test_lowvram.mp4"><img src="demo/test_lowvram.webp" width="100%" alt="Side by side: LowVRAM workflow, the same sunroom scene"></a>

### Made on a 12 GB card

A shot from *Maybe*, rendered on a 12 GB graphics card with a 4-step DMAD pass 1. It used the earlier script version of this face fix.

<a href="https://cdn.jsdelivr.net/gh/vrgamegirl19/VRGDG_CustomNodePack@d495c1c/optional_nodes/face_fix/demo/maybe_12gb.mp4"><img src="demo/maybe_12gb.webp" width="100%" alt="Side by side: a woman looks back over her shoulder in a doorway"></a>

## Pick a workflow

| | [HQ](workflows/VRGDG_H3_2Pass_FaceFix_HQ.json) | [LowVRAM](workflows/VRGDG_H3_2Pass_FaceFix_LowVRAM.json) |
| --- | --- | --- |
| **Made for** | More than 16 GB (made on 32 GB) | 12 to 16 GB (made on 12 GB) |
| **Pass 1** | 20 steps | 4 steps, DMAD LoRA |
| **Pass 2** | 4 steps, turbo LoRA | 2 steps, 2K refiner LoRA |
| **Pass 2 windows** | 8 seconds | 5 seconds |
| **Longest scene** | 15 seconds | 10 seconds |
| **Face fix** | 4 steps, denoise 0.30 | 4 steps, denoise 0.30 |
| **5-second test on an RTX 5090** | 16.8 minutes | 10.9 minutes |

Both make a 1920 x 1080 scene from your character pictures, a song and a prompt. The Video Builder is not needed.

### One person or several?

| Your video | Use |
| --- | --- |
| **One person** | The two workflows above |
| **More than one person** | [HQ, several people](workflows/VRGDG_H3_2Pass_FaceFix_HQ_MultiPerson.json) or [LowVRAM, several people](workflows/VRGDG_H3_2Pass_FaceFix_LowVRAM_MultiPerson.json) |

The versions for several people have the same settings. See [Videos with more than one person](#videos-with-more-than-one-person).

> [!NOTE]
> The shared LowVRAM workflow uses settings from scenes made on a 12 GB card, but the workflow file itself has only been run on an RTX 5090 so far. Reports from smaller cards are welcome in the [issues](https://github.com/vrgamegirl19/VRGDG_CustomNodePack/issues). Of the two versions for several people, HQ had a full test render. LowVRAM has the same changes and was not rendered separately.

## Quick start

1. **Install** this pack, [ComfyUI-KJNodes](https://github.com/kijai/ComfyUI-KJNodes), [ComfyUI-VideoHelperSuite](https://github.com/Kosinkadink/ComfyUI-VideoHelperSuite) and one upscaler pack: [H3-Causal-Upsampler](https://github.com/WillWu111/H3-Causal-Upsampler) for HQ, or [Comfyui_Minimax_h3_latent_Upscaler](https://github.com/LBH-123-AI/Comfyui_Minimax_h3_latent_Upscaler) for LowVRAM. Restart ComfyUI.
2. **Drag the workflow** onto the ComfyUI canvas. The **What you need** note lists every model file with its folder and download link.
3. **Fill in the green nodes:** a character sheet, face close-ups, who it is, the scene length, your song and your prompt.
4. **Press Run.** Both videos are saved in `output/H3_FaceFix`.

You don't need to change any other setting.

## How it works

```mermaid
flowchart LR
    A[Pass 1] --> B[Normal pass 2]
    A --> C[Find and follow<br>the face]
    C --> D[Refine it at<br>1024 x 1024]
    B --> E[Paste the<br>person back]
    D --> E
    B --> F([NORMAL video])
    E --> G([FACE FIX video])
```

1. **Find.** It finds the cuts, then follows the face through each shot with a steady square.
2. **Refine.** H3 redraws only that square, using your character sheet, the close-ups and the song, so the lips stay in sync.
3. **Paste.** Only the person goes back over the normal pass 2. The background stays as it was.

## Videos with more than one person

The workflows for several people look for **one person you choose**, and leave everybody else as they are. The [video tutorial](#more-than-one-person) shows every step.

1. Load the character sheet of the person to fix in **PICTURE 1**, and close-ups of the same person in **PICTURE 2**. Load the normal ref image of the other person in **PICTURE 3**. It is optional: H3 uses it to make the video, the face fix does not need it.
2. The workflow compares every face in the video with those pictures and follows the one that matches, also when people cross or stand close together.
3. Only that face is redrawn. The faces of other people inside the square keep the normal picture.

**Check the result in the CHECK picture.** Yellow is the person who gets fixed, blue is everybody else, and every face has a letter.

- **Wrong person?** Type the shot and the right letter in `pick_person`, for example `2=B`, and press Run again. `5=A+C` joins two pieces of the same person, and `7=none` leaves a shot as it is.
- **Somebody else sings or speaks too?** Type their words in `others_say`, one line each. Without this, your person moves the lips to them.
- **Face already large?** The shot list tells you to compare that shot with the NORMAL video, which can look better there.
- **People who look very much alike,** such as twins, can be mixed up. Use `pick_person` for those shots.

**What runs again when you press Run?**

| You changed | What is made again |
| --- | --- |
| `pick_person` or `others_say` | Only the face fix part |
| `skip_shots` | Only the last step, which puts the video back together |
| The seed, the prompt or a picture | The whole scene |
| Anything, after ComfyUI was closed or when it was started with `--cache-none` | The whole scene |

It fixes one person per run. The first run downloads a small face recognition model by itself ([SFace](https://huggingface.co/opencv/face_recognition_sface), 39 MB, Apache 2.0). It runs on your own PC, and nothing is uploaded.

### If you use a one-person workflow anyway

**The one-person HQ and LowVRAM workflows follow one face at a time.** They don’t automatically pick the person closest to the camera or the largest face in the frame. For each shot, the tracker favors faces it detects confidently and can follow without sudden jumps in position or size.

A background face can win, especially if the main character turns away or leaves the frame. The tracker can switch people, even within a shot. The character sheet and close-ups guide how H3 redraws the face. They don’t tell the tracker who to follow.

Check the **yellow box** in the `check_picture` preview. It shows five moments from each shot. If the box follows the wrong person, add that shot number to `skip_shots` and run again to keep the NORMAL version for that shot. `force_shots` can enable a repair, but it can’t select a person.

## When to use the normal version

The face fix can go wrong when:

- the face is **upside down** or **sideways**
- the shot is a **super close-up**
- **hands or arms** move in front of the face

**Swap those shots in your video editor.** Put the NORMAL video over the FACE FIX video for that shot. The shot list in the workflow gives you the time of every shot. You can also type the shot number in `skip_shots` and press Run again.

The one-person workflows can't choose who gets fixed. For scenes with more people, use the [workflows for several people](#videos-with-more-than-one-person). Faces close to the camera can look a little softer than in the normal version.

## Repair a video you already have

These workflows fix faces in a finished video, using a portrait of the person and LTX 2.5.

| Workflow | Use it for |
| --- | --- |
| [Face Fix H3 Easy](workflows/VRGDG_FaceFix_H3_Easy.json) | Short clips, with previews and before/after comparisons |
| [Face Fix H3 Long](workflows/VRGDG_FaceFix_H3_Long.json) | Longer videos, processed in batches and saved as one MP4 |
| [Face Fix](workflows/VRGDG_FaceFix_Workflow.json) | The original face repair workflow |

The [Easy and Long guide](workflows/AGENT_GUIDE.md) covers setup, settings and the API files.
