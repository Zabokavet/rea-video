"""Build and push the Kaggle kernel for one job: python3 push.py job.json"""
import base64, json, os, subprocess, sys
here = os.path.dirname(os.path.abspath(__file__))
job = json.load(open(sys.argv[1])); job["spec"] = json.load(open(os.path.join(here, "shots.json")))
for key, files in (("ref_b64", job.pop("ref_file", None)),):
    if files: job[key] = base64.b64encode(open(files, "rb").read()).decode()
if "frame_files" in job:
    job["frames_b64"] = {k: base64.b64encode(open(v, "rb").read()).decode() for k, v in job.pop("frame_files").items()}
d = os.path.join(os.environ.get("BUILD", "/tmp/kbuild"), job["slug"]); os.makedirs(d, exist_ok=True)
src = open(os.path.join(here, "kernel_main.py")).read().replace("__JOB__", base64.b64encode(json.dumps(job).encode()).decode())
open(os.path.join(d, "main.py"), "w").write(src)
user = job["user"]
json.dump({"id": f"{user}/{job['slug']}", "title": job["slug"].replace("-", " "), "code_file": "main.py", "language": "python",
           "kernel_type": "script", "is_private": True, "enable_gpu": True, "enable_internet": True, "machine_shape": "NvidiaTeslaT4",
           "dataset_sources": [], "kernel_sources": [], "competition_sources": []}, open(os.path.join(d, "kernel-metadata.json"), "w"))
subprocess.run(["kaggle", "kernels", "push", "-p", d], check=True)
