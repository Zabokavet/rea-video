# Military hero cinematic — Wan shot pack (90 s, 24 shots)

Wan generates one short clip per call (Wan 2.2: about 5 s at 720p, no audio; Wan 2.5: 5 or 10 s with native audio).
It cannot make a 90 s film with 12 scenes from one prompt: it would compress or drop most scenes and redraw the man
differently every time. So the brief below is split into **24 shots of 3–5 s**, one generation each, and stitched
with `assemble.sh`.

## 0. Keep the same man in every shot (do this first)

Text alone will not hold one face across 24 generations. Use image-to-video:

1. Make **one reference portrait** with an image model (prompt `ref_portrait` below). Pick the best one and keep it.
2. For each shot, make a **first frame** with that portrait as the character reference (any image model with
   reference/face lock), using the shot's prompt. Check face, beret emblem, gold stars and three medals.
3. Feed that first frame + the shot prompt to Wan **I2V**. Wan keeps the face from the first frame.

Shots where he is not visible (5a, 6a, 9a, 10a) can be plain text-to-video.

### ref_portrait
Photorealistic cinematic portrait, shot on ARRI Alexa 65, 85mm lens. A Haitian Black man, age 34, short black fade
haircut, clean-shaven, strong jaw, calm serious face, deep brown eyes, realistic skin with natural pores. Dark green
military dress uniform with gold buttons, gold stars on both shoulders, three medals on the left chest, black beret
with one small gold emblem. Neutral grey backdrop, soft golden key light from the left, chest-up, looking into the
lens. Real photograph, real fabric texture.

## 1. Blocks repeated in every prompt

**STYLE** (prepend to every shot):
> Photorealistic live-action film still in motion, real people, real locations, shot on ARRI Alexa 65, 24fps,
> shallow depth of field, teal-orange golden-hour grade, slow smooth camera, natural body movement.

**HERO** (prepend to every shot he appears in):
> The same Haitian Black man, 34, short black fade, clean-shaven, strong jaw, calm serious face, deep brown eyes,
> natural skin pores, dark green military dress uniform with gold buttons, gold shoulder stars, three medals on the
> left chest, black beret with one small gold emblem.

**NEGATIVE** (Wan negative prompt field, every shot):
> cartoon, anime, CGI, 3D render, video game, illustration, painting, plastic skin, waxy face, doll, deformed hands,
> extra fingers, extra limbs, distorted face, face morphing, different person, changing uniform, text, subtitles,
> captions, title, logo, watermark, flags with text, shaky camera, fast cuts, oversaturated, blurry, low quality,
> jpeg artifacts

Write one action per shot. Wan follows "subject + action + place + light + camera" best; the prompts below follow that order.

## 2. Shot list

Gen = clip length to generate (5 s; 10 s on Wan 2.5 if you prefer and trim). Use = seconds kept in the edit
(trim from the start of the best motion). File names match `assemble.sh`.

| # | Time | Use | Ref | Prompt (after STYLE + HERO) |
|---|------|-----|-----|-----------------------------|
| 01 | 0:00–0:05 | 5 | I2V | At sunrise he walks slowly toward camera across a wide wet stone plaza, a tall stone monument behind him, golden sunlight reflecting on the wet stones. Low-angle wide shot, slow dolly-in. Heroic, calm. |
| 02 | 0:05–0:08 | 3 | I2V | Low-angle medium shot, he keeps walking toward camera on the wet plaza, monument rising behind him, sun flare behind his shoulder, slow dolly backward matching his pace. |
| 03 | 0:08–0:12 | 4 | I2V | At sunset he kneels on one knee before rows of simple white battlefield memorial crosses on grass, head bowed, right hand on his heart. Wide shot, warm backlight, still and silent. |
| 04 | 0:12–0:15 | 3 | I2V | Close-up of his face, head bowed, eyes closed, right hand on his heart, warm sunset light on his skin, crosses soft in the background. Very slow push-in. |
| 05 | 0:15–0:19 | 4 | I2V | Inside a dark modern command center, he walks beside a female officer in a grey blazer past large wall screens showing maps without text. Medium tracking shot, blue screen light and warm orange practical lights. |
| 06 | 0:19–0:23 | 4 | I2V | He leans over a glowing map table with both hands on its edge, studying it, focused and serious, blue light from below and orange rim light on his face. Medium shot, slow push-in. |
| 07 | 0:23–0:27 | 4 | I2V | Extreme close-up of his face, eyes lowered toward the glowing map below frame, blue and orange light on realistic skin, tiny blinks. Static. |
| 08 | 0:27–0:30 | 3 | I2V | Extreme close-up, he lifts his eyes from the map straight into the camera and nods once, determined. Mouth closed. Static. |
| 09 | 0:30–0:34 | 4 | T2V | A large grey four-engine military transport plane flies above golden clouds at sunset. Majestic wide aerial shot, camera slowly tracking alongside. No markings, no text. |
| 10 | 0:34–0:38 | 4 | I2V | Inside the transport plane, he stands at the open rear cargo ramp door, holding a strap, wind moving his uniform, looking down at green land far below, bright sky outside. Medium shot from behind his shoulder. |
| 11 | 0:38–0:42 | 4 | T2V | Three paratroopers under round white parachutes descend peacefully over green and brown countryside in golden evening light. Wide drone shot, slow forward glide. |
| 12 | 0:42–0:46 | 4 | I2V | Profile close-up of him on a grassy field, watching the sky, a calm slight exhale, white parachutes soft in the background, golden light. Static. |
| 13 | 0:46–0:49 | 3 | I2V | Macro insert of a rugged tablet strapped to his wrist showing a topographic map without text, his real fingers tap the screen once, green uniform sleeve with gold button. |
| 14 | 0:49–0:53 | 4 | I2V | In a dark military tent he stands at a holographic map table, soft blue projected light glowing on his face, studying it. Medium shot, slow orbit. |
| 15 | 0:53–0:57 | 4 | T2V/I2V | Misty green jungle at dawn, a small team of four soldiers in tactical gear and helmets launches a small grey quadcopter drone, it lifts off from a soldier's hands, wet leaves, real fog. Medium wide shot. (He stands at the right edge in his uniform.) |
| 16 | 0:57–1:00 | 3 | I2V | Medium close-up of him in the misty jungle, looking up as the drone rises out of frame, calm and in control, wet leaves around him, fog and dawn backlight. Slow tilt up. |
| 17 | 1:00–1:04 | 4 | T2V | Two dusty sand-colored off-road military vehicles drive fast through orange desert dust at sunset. Dynamic side tracking shot, dust trails, sun low behind them. |
| 18 | 1:04–1:08 | 4 | I2V | The vehicle stops, he steps out of the passenger door onto the sand, dust drifting in the air, sunset backlight. Ends in a serious close-up of his face. |
| 19 | 1:08–1:11 | 3 | T2V | On a clean city street in daylight, two black SUVs drive slowly past, people on the sidewalk stop and watch respectfully. Medium wide shot, static. |
| 20 | 1:11–1:15 | 4 | I2V | He walks toward camera between two parked black SUVs on a city street, confident steady stride, natural daylight. Slow dolly backward. |
| 21 | 1:15–1:19 | 4 | I2V | In a sunny Haitian town square with colorful buildings, he shakes hands warmly with an elderly Haitian man in a white shirt, families and children blurred in the background. Medium two-shot. |
| 22 | 1:19–1:23 | 4 | I2V | Close-up, still holding the elderly man's hand, he smiles warmly for the first time, warm real sunlight, gentle background blur. |
| 23 | 1:23–1:27 | 4 | I2V | At sunset he stands in the center of a large hangar doorway, a grey transport plane behind him, six team members in tactical gear out of focus behind him. He looks into the camera and says calmly: "Nou la pou nou pwoteje." Medium shot, golden backlight. |
| 24 | 1:27–1:30 | 3 | I2V | Slow push-in from his face to his eyes, he looks straight into the lens, calm and powerful, golden backlight, mouth closed. Ends on his eyes. |

Team members, the officer and the elderly man never get his beret or dress uniform: they are described with
tactical gear, a grey blazer and a white shirt on purpose.

## 3. Sound

- **Wan 2.2**: no audio. Add everything in the edit.
- **Wan 2.5**: each clip gets its own audio, so a score generated per clip will not continue across cuts. Put only
  the clip's own sound in its prompt (wind, room tone, engines, footsteps, crowd), and lay **one 90 s score** over
  the whole edit (a music model or a licensed trailer track: slow strings and low drums from 0:00, building from
  1:00, peak at 1:23, final hit on 1:30).
- The line is only in shot 23. If Wan 2.5 voices it badly, record it or use a Creole TTS and place it at about 1:24.
- Language check: "Nou la pou nou pwoteje" is understandable, but the more natural Creole word order is
  **"Nou la pou pwoteje nou"** (we are here to protect you / us) or **"Nou la pou pwoteje pèp la"** (…to protect
  the people). Ask a native speaker before the final mix.

Ambient sound to add to the Wan 2.5 prompts: 01–02 wind, footsteps on wet stone · 03–04 soft wind, birds ·
05–08 command-center hum · 09–10 four turboprop engines, strong wind · 11–12 high wind, distant canopy flaps ·
13–14 screen tap, tent canvas · 15–16 jungle birds, drone whir · 17–18 engines, gravel, door · 19–20 city
ambience, SUV engines · 21–22 square crowd, children · 23–24 hangar room tone, distant engine.

## 4. Assemble

Put the trimmed-or-not clips in `clips/01.mp4` … `clips/24.mp4`, optionally the score in `score.wav`, then:

```bash
bash assemble.sh            # -> military_hero_90s.mp4 (1920x1080, 24 fps)
```

It cuts each clip to its "Use" length, conforms everything to 1080p/24 fps, concatenates with hard cuts and mixes
the clips' own audio under the score. Grade in the edit if shots differ in color.

## 5. Count and checks

- 24 generations minimum; budget 2–3 takes per shot with a face (about 60 total) because face/medal drift is the
  most common reject.
- Reject a take if: face changes, beret emblem or stars missing, medal count wrong, hands deformed, any text or
  logo appears.
- Optional: run the finished cut through this repo (`rea-video decompose military_hero_90s.mp4 -o out/hero`) to
  see the cut timeline and spot shots that read as AI/CGI.
