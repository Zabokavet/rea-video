"""Runs on a Kaggle T4. Stage 'frames': reference portrait + first frames (RealVisXL + IP-Adapter face).
Stage 'video': animate first frames with LTX-Video 2B (0.9.5). Outputs go to /kaggle/working."""
import base64, json, os, subprocess, sys, time, glob
JOB = json.loads(base64.b64decode("__JOB__"))
OUT = "/kaggle/working"
T0 = time.time()
def log(m): print(f"[{time.time()-T0:6.0f}s] {m}", flush=True)
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "diffusers>=0.34", "transformers>=4.48,<5",
                "accelerate", "sentencepiece", "imageio", "imageio-ffmpeg"], check=True)
import torch
from PIL import Image
S = JOB["spec"]
def full(shot, kind):
    hero = S["hero_img"] if kind == "img" else S["hero"]
    body = shot[kind].replace("the man", hero, 1) if shot["hero"] else shot[kind]
    return (body + ", " + S["style"]) if kind == "img" else (body + " " + S["style"].replace("film still", "film"))

def frames_stage():
    from diffusers import StableDiffusionXLPipeline, DPMSolverMultistepScheduler
    pipe = StableDiffusionXLPipeline.from_pretrained("SG161222/RealVisXL_V5.0", torch_dtype=torch.float16, variant="fp16").to("cuda")
    pipe.scheduler = DPMSolverMultistepScheduler.from_config(pipe.scheduler.config, use_karras_sigmas=True)
    neg = S["neg_img"]
    if JOB.get("ref_b64"):
        open(f"{OUT}/ref.png", "wb").write(base64.b64decode(JOB["ref_b64"]))
    else:
        rp = S["ref_prompt"].format(hero=S["hero"])
        for k in range(JOB.get("n_ref", 4)):
            g = torch.Generator("cuda").manual_seed(100 + k)
            pipe(rp, negative_prompt=neg.replace(", studio portrait", ""), width=896, height=1152, num_inference_steps=30, guidance_scale=5.0, generator=g).images[0].save(f"{OUT}/ref_{k}.png")
            log(f"ref_{k}")
        os.rename(f"{OUT}/ref_{JOB.get('ref_pick', 0)}.png", f"{OUT}/ref.png")
    ref = Image.open(f"{OUT}/ref.png").convert("RGB")
    pipe.load_ip_adapter("h94/IP-Adapter", subfolder="sdxl_models", weight_name="ip-adapter-plus-face_sdxl_vit-h.safetensors", image_encoder_folder="models/image_encoder")
    blank = Image.new("RGB", (224, 224), (0, 0, 0))
    for shot in [s for s in S["shots"] if s["id"] in JOB["ids"]]:
        pipe.set_ip_adapter_scale(JOB.get("ip_scale", 0.35) if shot["hero"] else 0.0)
        for k in range(JOB.get("n_take", 1)):
            g = torch.Generator("cuda").manual_seed(1000 + int(shot["id"]) * 10 + k)
            img = pipe(full(shot, "img"), negative_prompt=neg, ip_adapter_image=ref if shot["hero"] else blank,
                       width=1344, height=768, num_inference_steps=30, guidance_scale=5.0, generator=g).images[0]
            img.save(f"{OUT}/f{shot['id']}_{k}.png"); log(f"frame {shot['id']}_{k}")

def video_stage():
    from diffusers import LTXConditionPipeline
    from diffusers.pipelines.ltx.pipeline_ltx_condition import LTXVideoCondition
    from diffusers.utils import export_to_video
    from transformers import T5EncoderModel, T5TokenizerFast
    repo = "Lightricks/LTX-Video-0.9.5"
    dt = torch.float16 if JOB.get("fp16", True) else torch.bfloat16
    tok = T5TokenizerFast.from_pretrained(repo, subfolder="tokenizer")
    te = T5EncoderModel.from_pretrained(repo, subfolder="text_encoder", torch_dtype=torch.bfloat16).to("cuda")
    shots = [s for s in S["shots"] if s["id"] in JOB["ids"]]
    def enc(text):
        t = tok(text, padding="max_length", max_length=128, truncation=True, return_tensors="pt").to("cuda")
        with torch.no_grad():
            e = te(t.input_ids, attention_mask=t.attention_mask)[0]
        return e.to(dt), t.attention_mask
    embs = {s["id"]: (enc(full(s, "vid")), enc(S["neg_vid"])) for s in shots}
    del te; torch.cuda.empty_cache(); log("prompts encoded")
    pipe = LTXConditionPipeline.from_pretrained(repo, text_encoder=None, tokenizer=None, torch_dtype=dt).to("cuda")
    pipe.vae.enable_tiling()
    W, H, N = JOB.get("w", 832), JOB.get("h", 480), JOB.get("frames", 97)
    for s in shots:
        import io
        if JOB.get("frames_b64"): img = Image.open(io.BytesIO(base64.b64decode(JOB["frames_b64"][s["id"]]))).convert("RGB")
        else: img = Image.open(glob.glob(f"/kaggle/input/**/f{s['id']}.jpg", recursive=True)[0]).convert("RGB")
        r = max(W / img.width, H / img.height); img = img.resize((round(img.width * r), round(img.height * r)), Image.LANCZOS)
        l, t = (img.width - W) // 2, (img.height - H) // 2; img = img.crop((l, t, l + W, t + H))
        (pe, pm), (ne, nm) = embs[s["id"]]
        g = torch.Generator("cuda").manual_seed(7 + int(s["id"]))
        t1 = time.time()
        vid = pipe(conditions=[LTXVideoCondition(image=img, frame_index=0)], prompt_embeds=pe, prompt_attention_mask=pm,
                   negative_prompt_embeds=ne, negative_prompt_attention_mask=nm, width=W, height=H, num_frames=N,
                   num_inference_steps=JOB.get("steps", 40), guidance_scale=JOB.get("cfg", 3.0), decode_timestep=0.05,
                   decode_noise_scale=0.025, image_cond_noise_scale=0.0, generator=g, output_type="pil").frames[0]
        export_to_video(vid, f"{OUT}/v{s['id']}.mp4", fps=24)
        vid[len(vid) // 2].save(f"{OUT}/v{s['id']}_mid.jpg"); vid[-1].save(f"{OUT}/v{s['id']}_last.jpg")
        log(f"video {s['id']} in {time.time()-t1:.0f}s")

{"frames": frames_stage, "video": video_stage}[JOB["stage"]]()
log("done")
