# Writing prompts for Wan 2.2 (photoreal, cinematic, vertical)

Wan follows long, concrete, film-language prompts best. Write one paragraph in this order:

1. **Shot and camera**: shot size plus movement. Use one movement per clip.
   - Movements: slow dolly-in, dolly-out, tracking shot following from behind, low-angle push-in, orbit/arc around the subject, crane up, handheld close-up, static locked-off.
   - Lens: 35mm, 50mm, 85mm portrait lens, shallow depth of field, anamorphic.
2. **Subject**: age range, skin tone, build, hair, wardrobe (fabric and fit), expression. Fictional only.
3. **Action**: one clear, physically simple motion across about 5 s ("steps out of the car, buttons his jacket, glances up at the house"). Avoid several complex actions.
4. **Setting**: place, time of day, weather, two or three specific props.
5. **Light and color**: golden hour, soft key light, rim light, practical lamps, warm tungsten interior, wet reflective asphalt, teal-and-orange grade.
6. **Realism cues**: photorealistic, natural skin texture with visible pores, subtle micro-expressions, natural weight shift, realistic cloth physics, 35mm film grain, shot on ARRI Alexa.

Vertical 9:16: keep the subject centred and framed medium or full-body. Wide establishing shots read small on a phone.

Keep the default negative prompt (built into `studio.py`). Only add to it with `--negative` for a specific recurring defect.

## Example: the reference request

User: *"Create a realistic cinematic video of a wealthy Black businessman stepping out of a black Rolls-Royce in front of his luxury mansion."*

Prompt (brand replaced with a description):

> Low-angle cinematic tracking shot, 35mm anamorphic lens, shallow depth of field. A confident Black businessman in his late 40s, short salt-and-pepper beard, wearing a tailored charcoal three-piece suit and polished oxford shoes, steps out of the rear door of a gleaming black ultra-luxury sedan with a tall chrome grille, stands up straight, buttons his jacket and looks up at his house with a calm, satisfied half-smile. Behind him a white neoclassical mansion with tall columns, warm lights glowing in the windows, manicured hedges and a wet stone driveway. Golden-hour sunlight, soft rim light on his face and shoulders, reflections on the car's paint. Photorealistic, natural skin texture with visible pores, natural body weight shift, realistic fabric movement, subtle film grain, shot on ARRI Alexa.

## More templates

- **Restaurant**: "Slow dolly-in, 50mm. An elegant woman in her 30s with long dark curls and an emerald silk dress laughs softly at a candlelit table in an upscale restaurant, raising a glass of champagne; warm tungsten light, bokeh of chandeliers…"
- **Sports car**: "Low tracking shot beside a matte grey supercar driving along a coastal road at sunset; the driver, a man in his 30s in aviator sunglasses, glances toward the camera; motion blur on the wheels, warm backlight…"
- **Penthouse**: "Slow orbit around a businesswoman in a cream pantsuit standing at a floor-to-ceiling window of a penthouse at night, city lights below; she turns her head toward camera with a composed expression…"
