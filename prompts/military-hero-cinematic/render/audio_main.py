"""Runs on a Kaggle T4: 90 s orchestral score (MusicGen, continued in 3 parts) + the Creole line (MMS-TTS hat)."""
import subprocess, sys, time
T0 = time.time()
def log(m): print(f"[{time.time()-T0:6.0f}s] {m}", flush=True)
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "transformers>=4.48,<5", "accelerate", "scipy"], check=True)
import numpy as np, torch, scipy.io.wavfile as wav
from transformers import AutoProcessor, MusicgenForConditionalGeneration, VitsModel, AutoTokenizer
OUT = "/kaggle/working"
proc = AutoProcessor.from_pretrained("facebook/musicgen-large")
model = MusicgenForConditionalGeneration.from_pretrained("facebook/musicgen-large", torch_dtype=torch.float16).to("cuda")
sr = model.config.audio_encoder.sampling_rate
parts = [
 "slow epic cinematic orchestral trailer score, intro, soft sustained strings, low taiko drums, deep brass swells, heroic and emotional, 70 bpm, D minor, no vocals",
 "epic cinematic orchestral trailer score, gentle build, warm strings melody, soft timpani rolls, hopeful horns, 70 bpm, D minor, no vocals",
 "epic cinematic orchestral trailer score building up, driving staccato strings, heavier taiko drums, rising french horns, determined, 70 bpm, D minor, no vocals",
 "epic cinematic orchestral trailer score climax and powerful ending, full orchestra, huge drums, triumphant brass, choir pads, final big hit then ringing silence, 70 bpm, D minor, no vocals",
]
audio, ctx = None, 6 * sr   # MusicGen holds ~1500 tokens (30 s): 6 s prompt + 24 s new
for i, text in enumerate(parts):
    kw = dict(do_sample=True, guidance_scale=3.0, max_new_tokens=1200 if i else 1500)
    if audio is None:
        inp = proc(text=[text], padding=True, return_tensors="pt").to("cuda")
    else:
        inp = proc(audio=audio[-ctx:], sampling_rate=sr, text=[text], padding=True, return_tensors="pt").to("cuda")
        inp["input_values"] = inp["input_values"].half()
    with torch.no_grad():
        out = model.generate(**inp, **kw)[0, 0].float().cpu().numpy()
    if audio is None: audio = out
    else: audio = np.concatenate([audio[:-ctx], out])   # generated output starts with the prompt audio
    log(f"part {i} -> {len(audio)/sr:.1f}s")
audio = audio / (np.abs(audio).max() + 1e-6) * 0.9
wav.write(f"{OUT}/score.wav", sr, audio.astype(np.float32))
del model; torch.cuda.empty_cache()
tts = VitsModel.from_pretrained("facebook/mms-tts-hat").to("cuda"); tok = AutoTokenizer.from_pretrained("facebook/mms-tts-hat")
for k, line in enumerate(["Nou la pou nou pwoteje.", "Nou la pou pwoteje nou."]):
    torch.manual_seed(3)
    with torch.no_grad():
        w = tts(**tok(line, return_tensors="pt").to("cuda")).waveform[0].cpu().numpy()
    wav.write(f"{OUT}/line_{k}.wav", tts.config.sampling_rate, w.astype(np.float32))
log("done")
