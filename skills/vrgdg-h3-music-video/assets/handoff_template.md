# HANDOFF: <TITLE> music video (read this first if the context was reset)

Last updated <date time>. <What the user asked for, word for word if short; e.g. "keep going until the whole video is
done; at most 2 re-rolls per scene; keep a watch list".>

## Where everything is
| What | Where |
|---|---|
| Builder project | `<ComfyUI>/output/<project>`, id `<project id>` (the user works in: <which project>) |
| Work folder | `<project>/_claude_work/` (config.json, spec.py, timeline.json, lyrics_timed.json) |
| Logs | `logs/render.log`, `logs/review.txt`, `logs/reroll_list.txt`, `logs/watch_list.txt` |
| Takes | `takes/<project>/video_NNNN_takeK.mp4` |
| Skill scripts | `~/.claude/skills/vrgdg-h3-music-video/scripts/` |
| Python | `<ComfyUI>/python_embeded/python.exe` (pass `C:/path/to/project` paths in Git Bash) |

## Current state
- **Running:** <queue command and its scene list; PID if known>.
- **Done and accepted:** <scenes>.
- **Re-roll queue:** <scenes with reasons, and re-roll counts n/2>.
- **Watch list so far:** <scenes>.

## Settings
<model, steps, LoRA, denoise, feedforward rule, warm-up and cool-down>

## User rules from this session
- <every correction or preference the user gave, one line each>

## Remaining steps
1. <...>

**Monitoring:** Monitor on `logs/render.log` (grep `saved|ERROR|queue done`), re-armed every 30 minutes.
