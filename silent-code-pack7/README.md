# THE SILENT CODE — Pack 7 (5 narcissist Shorts)

Finished files are in `final/`:

| # | Video | Cover 16:9 (YouTube) | Cover 9:16 (FB/TikTok) |
|---|---|---|---|
| 1 | `final/01_reactive_abuse.mp4` | `final/01_reactive_abuse_cover_16x9.jpg` | `final/01_reactive_abuse_cover_9x16.jpg` |
| 2 | `final/02_fake_apology.mp4` | `final/02_fake_apology_cover_16x9.jpg` | `final/02_fake_apology_cover_9x16.jpg` |
| 3 | `final/03_no_contact_30_days.mp4` | `final/03_no_contact_30_days_cover_16x9.jpg` | `final/03_no_contact_30_days_cover_9x16.jpg` |
| 4 | `final/04_covert_narcissist.mp4` | `final/04_covert_narcissist_cover_16x9.jpg` | `final/04_covert_narcissist_cover_9x16.jpg` |
| 5 | `final/05_ruin_every_special_day.mp4` | `final/05_ruin_every_special_day_cover_16x9.jpg` | `final/05_ruin_every_special_day_cover_9x16.jpg` |

`final/verify_report.json` holds the automatic checks: length, 1080x1920 size, audio, and a Whisper
speech-to-text transcript compared word by word with the script.

## How they were made

Every frame is drawn in code (Pillow + numpy) and encoded with ffmpeg. No stock footage and no AI video model.

- **Voice:** Piper `en_US-norman-medium` (offline TTS), the same voice in all 5. It is pitched down about 6%,
  with low-end EQ and a little room. The script is read sentence by sentence, exactly as written. Each sentence is
  synthesized up to 14 times and Whisper keeps the take that best matches the script, since this voice
  sometimes garbles very short phrases.
- **Captions:** karaoke style, white text with a black stroke. The word being spoken turns gold. Word timings
  come from the synthesis itself.
- **Hook:** in big Anton type for the first 3 seconds, with the accent word coloured.
- **End:** the last frame holds for 1 s, then fades to black. No watermark, logo or channel name in the videos.
- **Sound:** a quiet ambience bed per skin plus small effects (door slam and impact, pen scratches, phone buzzes,
  clock ticks, candle breath), all synthesized.

| # | Skin |
|---|---|
| 1 | Dim interrogation room: two chairs facing each other, a blinking red recording light, slow push-ins, dust in the lamp cone. Red flash and camera shake on "explode". |
| 2 | Letter on a dark desk, shot from above: each apology is handwritten as it is spoken, then struck through in red. A closing door's shadow sweeps across at the end. |
| 3 | Phone face-up on a wooden table with a flip calendar (1→3→7→14→30). The phone lights up with texts and calls, then stays dark while cold night turns into warm morning light. |
| 4 | Quiet, muted, cold living room: one figure on the couch with head in hands. The camera pans to show a second figure in the corner, head bowed, apologizing. |
| 5 | Birthday table with cake, candles and warm bokeh. The warmth drains away as the figure at the table goes cold, and the candles blow out by themselves. |

## Rebuild

```bash
pip install piper-tts numpy pillow faster-whisper   # + ffmpeg
# voice: en_US-norman-medium.onnx(.json) from huggingface.co/rhasspy/piper-voices
WHISPER_DIR=whisper python3 tts.py voices/en_US-norman-medium.onnx work   # narration + word timings; each sentence
                                                           # is re-synthesized until Whisper hears the script
for n in 1 2 3 4 5; do python3 make.py $n work; done      # videos -> work/<slug>/<slug>.mp4
python3 covers.py work final                               # covers
python3 verify.py final                                    # checks
```

Fonts in `fonts/` (Anton, Montserrat, Caveat) are Google Fonts under the SIL Open Font License.
