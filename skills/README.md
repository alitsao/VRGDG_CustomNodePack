# Music video skills for Claude

Each folder contains a Claude skill and its supporting resources. To use the collection in Claude Code, copy the skill folders you need into your Claude skills directory. Keep the companion Builder, H3 film, and start-frame folders alongside the auto music video skills.

Open the [browser setup guide](skills-guide.html) for examples and a comparison of the models, custom nodes, audio tools, and song-generation options for each skill.

## MiniMax H3 prompt guides

- [MiniMax H3 prompting for music videos](vrgdg-h3-music-video/references/music-video-prompt-guide.md) starts with the difference between Ref2V and Image to Video + Ref Images. It gives a worked prompt for each and covers audio routing, shot continuity, and retakes.
- [Reference-to-video music video prompts](vrgdg-h3-music-video/references/prompt-writing.md) covers the six sections, reference order, timestamped shots, acting, and lyric cues.
- [Start frames and reference sheets](vrgdg-h3-image-ref-video/SKILL.md#5-video-prompts---3-shots-per-scene) explains how to bind numbered pictures and carry a character across camera cuts.
- [Band performance prompts](vrgdg-band-music-video/references/band-video-prompts.md) covers stage blocking, instrument cues, and keeping the cast consistent.

The code-drawn workflow uses Python, Node.js, Playwright, and FFmpeg. Install Playwright in the video project and install a Chromium browser with Playwright, or point CMV_CHROME to an existing Chrome executable.

The H3 workflows require the relevant ComfyUI models and Video Builder nodes. Set these environment variables where the workflow needs them:

| Setting | Purpose |
| --- | --- |
| COMFYUI_DIR | ComfyUI directory containing models and custom nodes |
| COMFYUI_OUTPUT_DIR | Override the directory where ComfyUI saves outputs |
| VRGDG_NODE_PACK | Installed Video Builder custom node directory |
| COMFYUI_PYTHON | Optional Python executable. Otherwise the helper uses its current Python. |
| COMFYUI_URL / VRGDG_API_URL | Override the local defaults for ComfyUI or the Video Builder API |
| CLAUDE_SKILLS_DIR | Override the directory used to find companion skills |
| ELEVENLABS_API_KEY / ELEVENLABS_KEY_FILE | Set a local credential only if using ElevenLabs |
| YUE2_ROOT | YuE2 install directory for original song generation |
| VRGDG_API_TOKEN | Local Builder credential when authentication is enabled |
| COMFYUI_LAUNCHER | Optional local executable or launcher script for the unattended watcher |

Keep credential files outside project and skill folders. Project templates use example names and paths and should be populated with the current project's assets.
