# KONPRANN LAJAN: Episode 01 pilot

Status: **DRAFT**. The narration uses `facebook/mms-tts-hat` (CC-BY-NC 4.0, non-commercial), approved by the owner
for the draft only. Replace it with the Google AI Studio voice before publishing. Episodes 02-09 wait for pilot approval.

| Step | Command | Output |
|---|---|---|
| Draft voice | `tts_draft_mms.py gen K N DIR` (K = 0..N-1), then `join DIR` | `audio/narration_raw.wav`, `audio/timing.json` |
| Bundle | `NODE_PATH=<node_modules with three, esbuild, opentype.js@1.3.4> ./build.sh` | `out/bundle.js` |
| Cues | `node render.js meta` | `audio/cues.json` |
| Music, SFX, mix | `sound.py` | `audio/mix.wav`, `audio/subtitles_ht.srt` |
| Frames | `node render.js part A B file.mp4`, then join with ffmpeg | `out/*.mp4` |

To swap the voice, replace `narration_raw.wav` and `timing.json` (word start/end times); scenes, subtitles and
sound cues all follow `timing.json`.

- `script_ep01.json`: the approved script, word for word.
- Music and sound effects are synthesized in `sound.py`; no samples are used.
- Fonts: Sora and Manrope (SIL Open Font License).
