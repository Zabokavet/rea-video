# One-time setup (phone only)

Claude does every step except creating the Kaggle account and pasting the token into a secure form.

| Step | Who | What |
|---|---|---|
| 1 | Claude | Installs the Kaggle CLI and this `studio/` folder (done). |
| 2a | You, in a phone browser | Sign up at kaggle.com (free). Settings → Phone verification (unlocks GPU and internet in notebooks). Settings → API → **Generate New Token**, then copy it. |
| 2b | Claude | Opens the secure credential form for host `api.kaggle.com`. You paste the token there; it is never shown in chat and never stored in the repo. Claude also asks you to approve allowing `www.kaggleusercontent.com` (where Kaggle serves job outputs) on this environment and saving your Kaggle username as `KAGGLE_USERNAME`. Use the username Kaggle shows in your profile URL; it can differ from your display name. |
| 3 | Claude, with your OK | Test render with Wan 2.2 TI2V-5B (about 18 GB downloaded **on Kaggle's machine**, not here). |
| 4 | Claude, with your OK | Optional higher-quality setup: Wan 2.2 14B image-to-video (compressed) plus a first-frame image model, about 25–35 GB more on Kaggle. |

After this, new sessions need no setup: the token stays on the cloud environment, the setup script reinstalls the Kaggle CLI, and the skill ships in this repository.

Nothing here costs money. Kaggle's free tier has no paid upgrade that this workflow uses; if Kaggle ever asks for payment, stop.

## Troubleshooting seen in practice

- **Job runs but has no GPU (`torch ... cuda False`) and no internet (`name resolution` errors)**: the Kaggle account is not phone-verified. Kaggle silently drops GPU and internet for unverified accounts even when the job requests them.
- **`409 Conflict` on push**: fixed in `studio.py` by reusing the notebook's `id_no` from `kaggle kernels pull -m`.
- **Output download blocked**: allow `www.kaggleusercontent.com` on the environment.
- **Job has internet but no GPU, log shows `torch ...+cpu`**: the notebook got pinned to Kaggle's CPU image (`gcr.io/kaggle-images/python@...`), e.g. after a `--no-run` save. Push once with metadata that has no `docker_image` field plus `--accelerator NvidiaTeslaT4`; `studio.py` never sends `docker_image`. Verified 2026-12-09: 2× Tesla T4 15 GB, torch 2.11 + CUDA 13, Python 3.13, 31 GB RAM.
