"""Verify each final MP4: format, length, audio, and narration word-for-word via Whisper ASR.
python3 verify.py <dir with mp4s> [whisper_dir]"""
import difflib, json, re, subprocess, sys
from pathlib import Path
from scripts_text import VIDEOS

NUM = {"2": "two", "30": "thirty", "20": "twenty", "1": "one", "3": "three", "5": "five", "4": "four", "14": "fourteen"}


def norm(text):
    text = text.lower().replace("a.m.", "am").replace("a m", "am")
    toks = re.findall(r"[a-z0-9']+", text.replace("’", "'"))
    return [x for x in (NUM.get(t, t).strip("'") for t in toks) if x]


def probe(f):
    j = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
        "stream=codec_type,width,height,r_frame_rate:format=duration", "-of", "json", str(f)]))
    v = next(s for s in j["streams"] if s["codec_type"] == "video")
    a = [s for s in j["streams"] if s["codec_type"] == "audio"]
    return float(j["format"]["duration"]), v["width"], v["height"], v["r_frame_rate"], bool(a)


def main():
    d = Path(sys.argv[1])
    from faster_whisper import WhisperModel
    m = WhisperModel("small.en", device="cpu", compute_type="int8", download_root=sys.argv[2] if len(sys.argv) > 2 else None)
    report = []
    for n, v in VIDEOS.items():
        f = d / f"{v['slug']}.mp4"
        dur, w, h, fps, has_a = probe(f)
        pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-f", "s16le", "-ac", "1", "-ar", "16000", "-"],
                             capture_output=True, check=True).stdout
        import numpy as np
        audio = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
        segs, _ = m.transcribe(audio, language="en", beam_size=5, initial_prompt="Narcissist, no contact, DARVO.")
        heard = " ".join(s.text for s in segs)
        ref, hyp = norm(v["narration"]), norm(heard)
        sm = difflib.SequenceMatcher(a=ref, b=hyp, autojunk=False)
        diffs = [(op, " ".join(ref[i1:i2]), " ".join(hyp[j1:j2])) for op, i1, i2, j1, j2 in sm.get_opcodes() if op != "equal"]
        acc = sum(b.size for b in sm.get_matching_blocks()) / len(ref)
        ok = 35 <= dur <= 55 and (w, h) == (1080, 1920) and has_a
        report.append(dict(video=n, slug=v["slug"], duration=round(dur, 2), size=f"{w}x{h}", fps=fps, audio=has_a,
                           format_ok=ok, asr_word_match=round(acc, 3), asr_differences=diffs, heard=heard.strip()))
        print(f"{n} {v['slug']}: {dur:.1f}s {w}x{h} audio={has_a} format_ok={ok} asr_match={acc:.1%} diffs={diffs}")
    (d / "verify_report.json").write_text(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
