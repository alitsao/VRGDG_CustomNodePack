# Audio, lyric timing, voices and the project track

## 1. Why each step exists

| Step | Tool | Why |
|---|---|---|
| Split the song | `split_stems.py` (Demucs htdemucs_ft) | H3 lip-syncs any visible face to any voice in its audio. Scenes without the singer render against a vocal-free copy, so bandmates and extras never mouth her lines. The final stitch still uses the real song. |
| Time every word | `elevenlabs.py stt` on the **vocal stem**, then `align_lyrics.py` | Per-shot lyric cues need word-level times. Scribe on the isolated vocals is more accurate than on the full mix. |
| Map vocal activity | `vocal_activity.py` | Scribe cuts held notes short and misses backing vocals. The stem's level shows where singing really is, for cuts and for the instrumental scenes. |
| Spoken intro and outro | `elevenlabs.py voices / tts / sfx / check`, then `build_track.py` | Extra story moments with no music. Eleven v4 voices plus ElevenLabs sound effects, mixed into one project track. |

## 2. Stems (Demucs)

```
"<ComfyUI>/python_embeded/python.exe" scripts/split_stems.py "<work>/source/song.wav" "<work>/audio/stems/song_vocals.wav" "<work>/audio/stems/song_no_vocals.wav"
```
- **Which Python:** run it with ComfyUI's embedded Python, which has demucs, torch and soundfile. The `demucs` command
  line can't save files there (torchaudio's FFmpeg backend fails), so the script calls the model directly.
- **GPU:** Split stems while ComfyUI is idle.
- **Output:** two 16-bit WAVs at the song's own sample rate and length, so the full tracks line up exactly.

## 3. Lyric timing

```
python scripts/elevenlabs.py --work W stt audio/stems/song_vocals.wav audio/stt/vocals_scribe.json
python scripts/align_lyrics.py --work W --words audio/stt/vocals_scribe.json        -> lyrics_timed.json
python scripts/vocal_activity.py audio/stems/song_vocals.wav --offset 16 [--detail 48 56]
```
- **Model:** Use Scribe `scribe_v2` with word timestamps.
- **The aligner** preserves the supplied spelling, interpolates missed words, and lists sung words absent from the lyrics file. Add any confirmed repeats to `lyrics.txt` and run it again.
- **Times are full-track times:** the song time plus intro_seconds. Everything downstream (timeline.json,
  shot_lyrics.py, the cue check) uses full-track times.
- **Check gaps before cutting in them.** Compare held notes with the isolated vocal stem. A transcript can report silence while a note is still sounding.

## 4. ElevenLabs setup

- **Credentials:** Set `ELEVENLABS_API_KEY` or `ELEVENLABS_KEY_FILE`. When the project supplies a key-file setting, use the configured line index. Keep key files outside skill and project folders.
- **Account capabilities:** `elevenlabs.py test` reports the plan and available credits. Use an output format supported by the account.
- **Speech:** Use the configured speech model. Find library voices with `elevenlabs.py voices --accent british --gender male --age young` or `--search cockney`, then reference an approved voice by ID.

## 5. Writing and checking the spoken lines

- **lines.json** (assets/lines_example.json) holds `voices` (who → voice_id and name) and `lines` (key, who, text).
- **Line length:** Aim for one short line per shot. Fit the line to the character and use the outro to pay off the story.
- **v4 bracket tags such as `[chuckles]`, `[laughs]`, `[smirking]`, `[shouting]`, `[grinning]`** are performed as
  sounds, not read aloud. Scribe confirmed this.
- **Check every take:** `elevenlabs.py check audio/voice/*.mp3` transcribes each one.
  - **Misheard words:** Rewrite ambiguous lines and verify the new take before using it for lip-sync.
  - **Timing:** Use the verified cue window in the shot prompt.
- Keep one approved voice per character throughout the project.

## 6. Sound effects

- **sfx.json** (assets/sfx_example.json): key, text, seconds, influence.
- **Check them too** with `elevenlabs.py check`. It should show only event tags such as [cheering] or
  [birds chirping], with no words. Speech inside ambience makes H3 animate mouths.
- **Loudness when mixed:**
  - ambience beds −27 to −30 LUFS under the dialogue;
  - one-shot effects about −15;
  - laughter about −17.

## 7. Building the project track

```
python scripts/build_track.py --work W          (reads track_plan.json)
```
- **track_plan.json** (assets/track_plan_example.json) sets the intro and outro lengths and places items at times,
  with trims and fades.
- **Voice levels:** voices sit at −16 LUFS, matching the −16 LUFS song, so the intro doesn't jump in level against
  the music.
- **Outputs:**
  - `audio/full_track.wav`: the intro, the song untouched, then the outro. This is the project audio and the final
    soundtrack.
  - `audio/full_track_no_vocals.wav`: the same with the vocal-free song. Renders for `inst` scenes use it.
- **Set intro_seconds** in config.json to the same value as the plan, so the lyric offsets match.
