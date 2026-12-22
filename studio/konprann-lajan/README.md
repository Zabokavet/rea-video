# KONPRANN LAJAN: Episode 01 pilot

Status: **DRAFT v2**. Narration: OmniVoice (`k2-fsa/OmniVoice`, weights CC-BY-NC, **non-commercial**), language `Haitian`,
modelled on a narrator clip from `davidguzmanr/open-bible-resources` (Haitian Creole, test row 591). The first MMS voice was
rejected by the owner. Episodes 02-09 wait for pilot approval.

| Step | Command | Output |
|---|---|---|
| Voice takes | `OmniVoice.generate(text, language="Haitian", ref_audio, ref_text)` on a GPU, 3 seeds per sentence; best takes in `audio/takes/` | `audio/takes/*.wav`, `takes.json` (word times) |
| Join voice | `voice_join.py` | `audio/narration_raw.wav`, `audio/timing.json` |
| Bundle | `NODE_PATH=<node_modules with three, esbuild, opentype.js@1.3.4> ./build.sh` | `out/bundle.js` |
| Cues | `node render.js meta` | `audio/cues.json` |
| Music, SFX, mix | `sound.py` | `audio/mix.wav`, `audio/subtitles_ht.srt` |
| Frames | `node render.js part A B file.mp4`, then join with ffmpeg | `out/*.mp4` |

To swap the voice, replace `narration_raw.wav` and `timing.json` (word start/end times); scenes, subtitles and
sound cues all follow `timing.json`.

- `script_ep01.json`: the approved script, word for word.
- Music and sound effects are synthesized in `sound.py`; no samples are used.
- Fonts: Sora and Manrope (SIL Open Font License).
