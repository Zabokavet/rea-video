# studio: free text-to-video from your phone

Type a video idea in Claude Code (for example in the Claude app on your phone). Claude writes a cinematic prompt, renders it with open-source **Wan 2.2** in **ComfyUI** on a **free Kaggle GPU**, and sends back a playable MP4 (vertical 9:16 by default).

- `skill/`: the Claude Code skill (`video-studio`), also linked at `.claude/skills/video-studio`
- `studio.py`: local controller (`doctor`, `render`, `status`, `fetch`)
- `kaggle_runner.py`: what runs on the Kaggle GPU (pinned ComfyUI, model download, render, H.264 encode)
- `docs/SETUP.md`: one-time setup; `docs/RESULTS.md`: measured run times
- `outputs/`: finished MP4s (not committed)

No paid APIs: Wan 2.2 (Apache-2.0), ComfyUI (GPL-3.0), Kaggle free GPU quota.
