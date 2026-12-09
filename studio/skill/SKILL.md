---
name: video-studio
description: Generate a real, playable MP4 video from a plain-English description using free open-source models (Wan 2.2 via ComfyUI) on a free Kaggle GPU, then send the MP4 to the user. Use when the user asks to create, generate, make or render a video, clip, reel, TikTok or cinematic scene (text-to-video), or to animate a photo (image-to-video). Not for analysing an existing video (that is the rea-video skill).
---

# video-studio: words → MP4, from a phone

The user works only from the Claude app on a phone. Do everything yourself; never ask them to open Kaggle, a terminal, or a notebook. Paths are relative to the repo root.

## 0. Preflight (every session, ~5 s)

```bash
python3 studio/studio.py doctor
```

- `ready` → continue.
- `kaggle CLI` missing → `uv tool install kaggle --with six` (the environment setup script normally does this).
- `KAGGLE_USERNAME` or `Kaggle API login` missing → follow `studio/docs/SETUP.md` (one-time; the token goes through the secure credential form, never into chat).

## 1. Turn the request into a Wan 2.2 prompt

Read `studio/skill/references/prompting.md` and write ONE English paragraph (60–120 words): subject, action, setting, camera, lens, light, realism cues. Defaults unless the user says otherwise: vertical 9:16, 5 seconds, `--quality hd`.

- Fictional people only. If a request names or imitates a real person, write a fictional character instead and say so.
- Brand names (Rolls-Royce, Ferrari, Rolex…) don't render reliably and logos come out garbled; describe the object instead ("a black ultra-luxury sedan with a tall chrome grille") and tell the user in one line.
- One clip = one continuous shot of about 5 seconds. For a longer story, split it into shots (section 4).
- Show the user the final prompt in one short block, then render straight away; don't wait for approval unless the request is genuinely ambiguous.

## 2. Render (in the background)

```bash
python3 studio/studio.py render "<prompt>" --name "<3-5 word name>" [--quality hd|preview] [--aspect 9:16|16:9|1:1] [--seconds 1-5] [--image path/to/start.jpg] [--seed N]
```

- Run it with the Bash tool's `run_in_background: true`; it polls Kaggle and can take 15–60 min. You'll be notified when it exits, so don't poll or sleep.
- Tell the user the expected wait: `preview` about 5–15 min, `hd` about 20–45 min. The first job in a fresh Kaggle session also downloads about 18 GB of models on Kaggle's side (a few minutes). These are estimates; replace them with measured times from `studio/docs/RESULTS.md` once there are some.
- Only one render at a time (one free GPU). If the user queues more, run them one after another.
- `--image`: the user's uploaded photo, or a frame you have, becomes the first frame (image-to-video). Use it for a consistent character across shots.

## 3. Deliver

When the background command finishes, read its output:

- A line `MP4: <path>` → send that file with `SendUserFile` (`display: "render"`, status `normal`, or `proactive` if the user has gone quiet). The caption gives the seed and settings in one line. The `.jpg` next to it is a poster frame and needn't be sent.
- Still queued/running after the wait limit → run `python3 studio/studio.py status`; when complete, `python3 studio/studio.py fetch`.
- Failure → the Kaggle logs are in `studio/.jobs/<job>/kaggle_output/` (`comfyui_tail.log`, `*.log`); also `kaggle kernels logs <user>/rea-studio-render`. Diagnose, fix, retry once, then tell the user plainly what failed. Never say a video exists unless `MP4:` was printed and the file was verified.

## 4. Longer videos (multi-shot)

Render each shot as its own clip (same character description, same lighting words, ideally `--image` from the previous shot's last frame), then join:

```bash
ffmpeg -f concat -safe 0 -i list.txt -c copy studio/outputs/<name>_full.mp4   # list.txt: file '<abs path>' per line
```

Extract a last frame for the next shot with `ffmpeg -sseof -0.1 -i clip.mp4 -frames:v 1 last.jpg`.

## Limits to tell the user when relevant

- Kaggle free GPU: about 30 GPU-hours a week, sessions up to 12 h, queues sometimes. Each job is capped at 3 h so it can't eat the week's quota.
- The current model is Wan 2.2 TI2V-5B (draft-to-good quality). Hands, text and fast motion can still glitch, so re-roll with a new seed. The higher-quality 14B setup isn't installed yet (see `studio/docs/SETUP.md`, Step 4) and needs the user's OK for its download.
- Realistic AI video posted to TikTok, Instagram or Facebook must be labelled as AI-generated on those platforms.
