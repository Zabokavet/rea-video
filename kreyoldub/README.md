# KreyòlDub

KreyòlDub is a private web app that turns a short video in English, French, Spanish, Portuguese or another
language into a **Haitian Creole (Kreyòl Ayisyen)** dub. It transcribes the speech, translates it into natural
spoken Kreyòl, lets you edit every line, voices it with a Haitian voice, lip-syncs the speaker and keeps the
original music and ambience. You download the result as an MP4.

```
Upload ─► separate voice/background ─► detect language + transcribe ─► translate to Kreyòl
       ─► YOU review & edit ─► Kreyòl voice ─► fit timing ─► lip sync ─► mix with background ─► MP4
```

## What runs where

| Step | Provider | Needs |
|---|---|---|
| Separate dialogue from music/ambience | UVR MDX-Net ONNX model, **runs locally** (downloads ~67 MB once, checksum-verified) | nothing |
| Language detection + transcription | ElevenLabs Scribe v2 first (timestamps, speaker labels, language). Falls back to OpenAI `whisper-1`, and after OpenAI retires that model (2027-02-26) to `gpt-transcribe` with local voice-activity timestamps. | `ELEVENLABS_API_KEY` and/or `OPENAI_API_KEY` |
| Translation into Kreyòl | OpenAI chat model with a Haitian dubbing-adapter prompt: IPN orthography, everyday spoken Kreyòl, a syllable budget per line. The configured model (`gpt-4.1`) is checked against your account, and the best available one is used if it's gone. | `OPENAI_API_KEY` |
| Haitian Creole voice | **ElevenLabs** (recommended): your voices, Voice Library voices, or a consenting speaker's clone. OpenAI TTS is a secondary option. | `ELEVENLABS_API_KEY` |
| Voice reference / cloning | ElevenLabs Instant Voice Cloning. Needs a consent attestation, and the samples are not stored. | `ELEVENLABS_API_KEY` |
| Lip sync | Sync (sync.so) `lipsync-2` / `lipsync-2-pro` | `SYNC_API_KEY` |
| Timing fit, mixing, MP4 render | FFmpeg + numpy, **local** | ffmpeg |

If a key is missing, its step shows **"not configured"** in the progress view and is skipped. The app never
substitutes made-up transcripts, translations or audio. Without lip sync it still renders an audio-only dub,
and the result is labelled **"NOT lip-synced"**.

## Run it (5 minutes)

Requirements: Python 3.10+ and FFmpeg (`brew install ffmpeg`, `sudo apt install ffmpeg`, or ffmpeg.org on Windows).

```bash
git clone <this repo> && cd rea-video
python3 -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r kreyoldub/requirements.txt
cp kreyoldub/.env.example .env                           # then put your keys in .env
python -m kreyoldub                                      # → open http://127.0.0.1:8000 in Chrome
```

To try it on your phone over the same Wi-Fi, set `KREYOLDUB_PASSWORD` in `.env`, run
`python -m kreyoldub --host 0.0.0.0`, and open `http://<your-computer-ip>:8000`. The server won't listen on
the network without a password.

### One-click cloud deploy (a link you can open in Chrome anywhere)

The repo includes a Render blueprint (`render.yaml`). On render.com: **New → Blueprint → connect this GitHub
repo → Apply**. When asked, fill in `KREYOLDUB_PASSWORD`, `OPENAI_API_KEY`, `ELEVENLABS_API_KEY` and
`SYNC_API_KEY`. After the build, Render gives you a `https://kreyoldub-xxxx.onrender.com` link protected by your
password. It uses a paid Starter instance with a 10 GB disk, so uploads survive restarts.

### Docker / other hosts

```bash
docker build -f kreyoldub/Dockerfile -t kreyoldub .
docker run -p 8000:8000 --env-file .env -v kreyoldub-data:/data kreyoldub
```

This image deploys as is to Render, Railway, Fly.io or any VM. Set the same variables in the host's
secret settings, attach a persistent disk at `/data`, and **always set `KREYOLDUB_PASSWORD`**. For a
temporary link to a server on your own computer, `cloudflared tunnel --url http://localhost:8000` prints a
public https URL. Keep the password on, and stop the tunnel when you're done.

## Getting the API keys

1. **OpenAI**: platform.openai.com → API keys → create a key → `OPENAI_API_KEY`. Used for Whisper
   transcription and translation.
2. **ElevenLabs**: elevenlabs.io → Developers / API keys → `ELEVENLABS_API_KEY`. The key needs Text to
   Speech and Voices permissions (plus Speech to Text if you use Scribe). Voice cloning needs a paid plan.
3. **Sync**: sync.so → dashboard → API keys → `SYNC_API_KEY`. Direct uploads are limited to 20 MB, so
   KreyòlDub re-encodes larger clips at the same resolution before sending them.

Restart the server after changing `.env`. The coloured dots in the header show what is configured. Then
click **Test API keys** (top right): it makes cheap read-only calls to each service and reports whether the key
works, which models will be used, and your ElevenLabs quota. Do this before your first real video.

**The cheapest complete setup** is ElevenLabs (transcription + Haitian voice) + OpenAI (translation) + Sync
(lip sync). Without Sync you still get a dubbed MP4, just not lip-synced.

## Getting an authentic Haitian voice

The voice decides how good the dub sounds, so:

- **Use a native Haitian speaker's voice.** Under *Voice selection → Find Haitian voices* you can search the
  ElevenLabs Voice Library and add a voice. Voices whose name or labels mention Haiti/Kreyòl are marked 🇭🇹.
- **Or clone a consenting speaker.** Upload 1–3 minutes of clean Kreyòl speech, give the speaker's name and
  tick the consent box. Only the sample hashes and the consent record are logged (`voice_consent_log.jsonl`).
  The audio goes straight to ElevenLabs and is not kept here. You can delete cloned voices from the app.
- **Model choice:** `eleven_v3` (default) is the most expressive and understands the emotion tags KreyòlDub
  adds per line (happy, sad, whisper…). `eleven_multilingual_v2` is steadier and uses request stitching, so
  neighbouring lines keep a continuous intonation. Try both on your clip.
- **Language support:** Check ElevenLabs' current language list for Haitian Creole support in your chosen model.
  We could not confirm it while building this. A native Haitian voice reading well-written Kreyòl is what
  avoids a "French accent". Leave `ELEVENLABS_LANGUAGE_CODE` empty unless ElevenLabs documents a Haitian
  code for your model.
- OpenAI TTS is prompted to speak with a Haitian accent, but its voices are not Haitian. Treat it as a fallback
  and judge it by ear.
- Use **▶ Hear** on any line before rendering. Have a native speaker approve the script and audio before
  you publish anything.

## Editing tips

- Each line shows `~syllables / budget`. Green fits naturally. Amber will be sped up a little (capped by *Max
  speed-up*). Red is too long for good lip sync, so rephrase it shorter.
- After a render, each line reports how it fit ("Sped up 1.12×", "Too long by 0.8 s — shorten").
- Lines can borrow silence up to the next line. You can change start/end times, speakers and emotions, add
  lines, or delete them.
- *Context for the translator* (e.g. "comedy sketch, very informal, Cap-Haïtien audience") improves the tone.

## Privacy and security

- Single-password login (HMAC-signed, HttpOnly, SameSite=Strict cookie). Every API route and file is behind it.
- Uploads go into private per-project folders (`~/.kreyoldub/jobs/<uuid>`, mode 700) and are served only
  through an authenticated whitelist. There are no public URLs, and pages send `noindex` and a strict CSP.
- *Delete video & files* removes a project and everything derived from it. Projects untouched for
  `KREYOLDUB_RETENTION_HOURS` (default 7 days) are deleted automatically.
- API keys are read on the server only. The browser sees whether a feature is configured, never the key.
- Your clips are sent to the configured providers (OpenAI, ElevenLabs, sync.so) for processing, under their
  data policies.

## Limits of this first test version

- Tuned for 15–60 s clips with one visible speaker. It accepts up to 180 s (`KREYOLDUB_MAX_SECONDS`).
- Multiple speakers: Scribe or `gpt-4o-transcribe-diarize` label speakers automatically, and you can also
  assign speakers by hand. Each speaker gets its own voice. Lip sync is applied to the whole frame, and sync.so
  decides which face to animate. Multi-face scenes are less reliable.
- Lip sync re-encodes the video on sync.so's side. Without lip sync the original video stream is kept
  bit-for-bit.
- Separation quality depends on the mix. If separation fails, the original audio is lowered under the dub,
  and the app says so.

## Developer notes

- Code: `kreyoldub/app.py` (FastAPI routes, auth), `jobs.py` (pipeline, job state), `media.py` (FFmpeg/numpy),
  `providers/` (one module per capability: `stt`, `translate`, `tts`, `lipsync`, `separation`). To swap a vendor,
  edit or add a provider module. The pipeline only calls `transcribe / translate / synthesize / lipsync`.
- Reliability: transcription falls back across providers. Translation retries incomplete answers and works in
  batches of 40 lines. ElevenLabs calls retry without optional fields a model rejects. Sync's `NO_OP` (no face
  found) becomes a clear error. Jobs interrupted by a server restart are marked so you can re-run them, and the
  Kreyòl dialogue is loudness-matched to the original speaker.
- Tests: `python3 -m pytest -q tests/test_kreyoldub.py`. HTTP is mocked to check the request shapes. The web
  test runs the real FFmpeg pipeline on a synthetic clip.
