"""KreyòlDub: timing/mixing helpers, provider request shapes (HTTP mocked), and the full web pipeline
on a synthetic clip. Network providers are mocked here only to test our plumbing — the app itself never
fakes AI output."""
from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path

import numpy as np
import pytest

from kreyoldub import media
from kreyoldub.config import Settings
from kreyoldub.providers import NotConfigured
from kreyoldub.providers import lipsync as lipsync_p
from kreyoldub.providers import stt as stt_p
from kreyoldub.providers import translate as translate_p
from kreyoldub.providers import tts as tts_p

pytestmark = pytest.mark.skipif(not media.ffmpeg_available(), reason="ffmpeg required")


def _settings(tmp_path, monkeypatch, **env):
    for k in ("OPENAI_API_KEY", "ELEVENLABS_API_KEY", "SYNC_API_KEY", "KREYOLDUB_PASSWORD"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("KREYOLDUB_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("KREYOLDUB_SEPARATION", "off")
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    return Settings.from_env()


def _tone(path: Path, seconds: float, freq: int = 440) -> Path:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"sine=frequency={freq}:duration={seconds}",
                    "-ac", "1", "-b:a", "128k", str(path)], check=True)
    return path


def _video(path: Path, seconds: float = 16) -> Path:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=size=640x360:rate=25:duration={seconds}",
                    "-f", "lavfi", "-i", f"sine=frequency=220:duration={seconds}", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-shortest", str(path)], check=True)
    return path


class FakeResp:
    def __init__(self, status=200, body=None, content=b""):
        self.status_code, self._body, self.content = status, body, content
        self.text = json.dumps(body) if body is not None else ""

    def json(self):
        if self._body is None:
            raise ValueError
        return self._body


# ---------------- media ----------------

def test_plan_fit_borrows_silence_then_speeds_up_then_flags():
    ok = media.plan_fit(2.5, 1.0, 3.0, 5.0, 20, 1.3)          # 2.5 s fits in the 3.92 s up to the next line
    assert ok["status"] == "ok" and ok["speed"] == 1.0
    sped = media.plan_fit(4.5, 1.0, 3.0, 5.0, 20, 1.3)        # needs 1.15x
    assert sped["status"] == "sped_up" and 1.1 < sped["speed"] <= 1.3
    long = media.plan_fit(8.0, 1.0, 3.0, 5.0, 20, 1.3)
    assert long["status"] == "too_long" and long["speed"] == 1.3 and long["overflow"] > 0


def test_atempo_chain_and_stretch(tmp_path):
    assert media.atempo_chain(1.25) == "atempo=1.25000"
    assert media.atempo_chain(3.0).count("atempo") == 2
    x = media.load(_tone(tmp_path / "t.mp3", 2.0))
    y = media.time_stretch(x, 1.25, tmp_path / "w")
    assert abs(y.shape[1] / media.SR - 1.6) < 0.08


def test_place_mix_and_trim():
    track = np.zeros((2, media.SR * 2), np.float32)
    clip = np.full((2, media.SR // 2), 0.5, np.float32)
    media.place(track, clip, 1.8)                             # runs past the end: must be cut, not crash
    assert track[:, -2000:-1000].max() > 0.4 and track[:, :media.SR].max() == 0
    padded = np.concatenate([np.zeros((2, 4410), np.float32), clip, np.zeros((2, 4410), np.float32)], axis=1)
    assert media.trim_silence(padded).shape[1] < padded.shape[1]
    bg = np.full((2, media.SR * 2), 0.9, np.float32)
    out = media.mix(track, bg, duck_db=12, spans=[(1.8, 2.0)])
    assert np.abs(out).max() <= 0.981
    plain = media.mix(np.zeros_like(track), bg)
    assert out[0, 1000] == pytest.approx(plain[0, 1000], rel=1e-3)   # far from speech: background untouched


# ---------------- providers ----------------

def test_scribe_word_grouping_splits_on_speaker_and_pause():
    words = [{"text": "Hello", "start": 0.0, "end": 0.4, "type": "word", "speaker_id": "speaker_0"},
             {"text": " ", "type": "spacing"},
             {"text": "there.", "start": 0.45, "end": 0.8, "type": "word", "speaker_id": "speaker_0"},
             {"text": "Hi!", "start": 0.9, "end": 1.2, "type": "word", "speaker_id": "speaker_1"},
             {"text": "Later", "start": 3.0, "end": 3.4, "type": "word", "speaker_id": "speaker_1"}]
    segs = stt_p.group_words(words)
    assert [s["text"] for s in segs] == ["Hello there.", "Hi!", "Later"]
    assert [s["speaker"] for s in segs] == ["speaker_0", "speaker_1", "speaker_1"]
    assert stt_p.normalise_language("english")["code"] == "en"
    assert stt_p.normalise_language("fra")["name"] == "French"


def test_whisper_request_and_parse(tmp_path, monkeypatch):
    s = _settings(tmp_path, monkeypatch, OPENAI_API_KEY="sk-test")
    seen = {}

    def fake(method, url, **kw):
        seen.update(method=method, url=url, data=kw.get("data"), auth=kw["headers"]["Authorization"])
        return FakeResp(body={"language": "spanish", "duration": 3.0, "text": "Hola amigos",
                              "segments": [{"start": 0.0, "end": 1.5, "text": " Hola amigos "}]})
    monkeypatch.setattr("requests.request", fake)
    res = stt_p.transcribe(s, _tone(tmp_path / "a.mp3", 1))
    assert seen["url"].endswith("/audio/transcriptions") and ("response_format", "verbose_json") in seen["data"]
    assert res["language"]["name"] == "Spanish" and res["segments"][0]["text"] == "Hola amigos"


def test_stt_not_configured(tmp_path, monkeypatch):
    with pytest.raises(NotConfigured):
        stt_p.transcribe(_settings(tmp_path, monkeypatch), tmp_path / "x.mp3")


def test_translation_prompt_and_validation(tmp_path, monkeypatch):
    segs = [{"id": 1, "start": 0, "end": 2, "text": "How are you?"}, {"id": 2, "start": 2, "end": 4, "text": "Fine."}]
    m = translate_p.build_user_message(segs, "English", "friendly vlog")
    assert '"max_syllables": 11' in m and "friendly vlog" in m
    assert "Haitian Creole" in translate_p.SYSTEM_PROMPT and "IPN" in translate_p.SYSTEM_PROMPT
    with pytest.raises(Exception):
        translate_p.parse_response('{"segments":[{"id":1,"kreyol":"Kijan ou ye?"}]}', [1, 2])
    s = _settings(tmp_path, monkeypatch, OPENAI_API_KEY="sk-test")
    content = json.dumps({"source_language": "English", "segments": [{"id": 1, "kreyol": "Kijan ou ye?"},
                                                                      {"id": 2, "kreyol": "M byen."}]})
    monkeypatch.setattr("requests.request", lambda *a, **k: FakeResp(body={"choices": [{"message": {"content": content}}]}))
    res = translate_p.translate(s, segs, "English")
    assert res["lines"] == {1: "Kijan ou ye?", 2: "M byen."}


def test_elevenlabs_tts_request(tmp_path, monkeypatch):
    s = _settings(tmp_path, monkeypatch, ELEVENLABS_API_KEY="el-test", ELEVENLABS_TTS_MODEL="eleven_multilingual_v2")
    seen = {}

    def fake(method, url, **kw):
        seen.update(url=url, body=kw["json"], key=kw["headers"]["xi-api-key"], params=kw.get("params"))
        return FakeResp(content=b"ID3mp3" * 100)
    monkeypatch.setattr("requests.request", fake)
    out = tts_p.synthesize(s, "elevenlabs", text="Bonjou tout moun", voice="abc123", emotion="happy",
                           previous_text="Anvan", next_text="Apre")
    assert out == b"ID3mp3" * 100 and seen["url"].endswith("/text-to-speech/abc123")
    assert seen["body"]["model_id"] == "eleven_multilingual_v2" and seen["body"]["previous_text"] == "Anvan"
    assert "[" not in seen["body"]["text"]                    # audio tags only for v3


def test_v3_uses_audio_tags_and_discrete_stability(tmp_path, monkeypatch):
    s = _settings(tmp_path, monkeypatch, ELEVENLABS_API_KEY="el-test", ELEVENLABS_TTS_MODEL="eleven_v3")
    seen = {}
    monkeypatch.setattr("requests.request", lambda m, u, **kw: (seen.update(kw["json"]), FakeResp(content=b"x" * 500))[1])
    tts_p.synthesize(s, "elevenlabs", text="Mwen kontan anpil!", voice="v", emotion="excited", style="expressive")
    assert seen["text"].startswith("[excited]") and seen["voice_settings"] == {"stability": 0.0}
    assert "previous_text" not in seen


def test_sync_lipsync_flow(tmp_path, monkeypatch):
    s = _settings(tmp_path, monkeypatch, SYNC_API_KEY="sync-test")
    v, a = _video(tmp_path / "v.mp4", 2), _tone(tmp_path / "a.wav", 2)
    calls = []

    def fake(method, url, **kw):
        calls.append((method, url))
        if method == "POST":
            assert set(kw["files"]) == {"video", "audio"} and kw["data"]["model"] == "lipsync-2"
            assert json.loads(kw["data"]["options"]) == {"sync_mode": "cut_off"}
            return FakeResp(body={"id": "gen_1", "status": "PENDING"})
        return FakeResp(body={"id": "gen_1", "status": "COMPLETED", "outputUrl": "https://cdn.example/out.mp4"})

    class Dl:
        status_code = 200
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def iter_content(self, n): yield b"mp4data"
    monkeypatch.setattr("requests.request", fake)
    monkeypatch.setattr("requests.get", lambda *a, **k: Dl())
    out = tmp_path / "o.mp4"
    lipsync_p.lipsync(s, v, a, out, poll_s=0)
    assert out.read_bytes() == b"mp4data" and calls[1] == ("GET", "https://api.sync.so/v2/generate/gen_1")


# ---------------- web app end to end ----------------

def _wait(client, jid, statuses=("review", "done", "error"), timeout=60):
    t0 = time.time()
    while time.time() - t0 < timeout:
        j = client.get(f"/api/jobs/{jid}").json()
        if j["status"] in statuses:
            return j
        time.sleep(0.2)
    raise AssertionError(f"job stuck in {j['status']}")


def test_web_pipeline_end_to_end(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from kreyoldub.app import create_app

    s = _settings(tmp_path, monkeypatch)
    client = TestClient(create_app(s))
    st = client.get("/api/status").json()
    assert st["features"]["transcription"]["configured"] is False and st["features"]["render"]["configured"]
    assert "sk-" not in json.dumps(st)

    # upload validation
    r = client.post("/api/jobs", files={"file": ("x.avi", b"abc", "video/x-msvideo")})
    assert r.status_code == 400
    vid = _video(tmp_path / "clip.mp4", 16)
    job = client.post("/api/jobs", files={"file": ("clip.mp4", vid.read_bytes(), "video/mp4")}).json()
    jid = job["id"]
    assert job["stages"]["upload"]["status"] == "done"
    assert client.get(f"/api/jobs/{jid}/files/preview.mp4").status_code == 200
    assert client.get(f"/api/jobs/{jid}/files/../job.json").status_code == 404

    # analyze without keys: clearly "not configured", no invented transcript
    client.post(f"/api/jobs/{jid}/analyze", json={})
    job = _wait(client, jid)
    assert job["stages"]["transcribe"]["status"] == "not_configured" and job["segments"] == []

    # manual lines -> render is refused while TTS is missing
    segs = [{"start": 1.0, "end": 4.0, "speaker": "A", "text": "Hello", "kreyol": "Bonjou tout moun"},
            {"start": 6.0, "end": 9.0, "speaker": "A", "text": "Bye", "kreyol": "Na wè pita"}]
    job = client.put(f"/api/jobs/{jid}/segments", json={"segments": segs, "speakers": {"A": {"voice": "v1"}}}).json()
    assert len(job["segments"]) == 2 and job["speakers"]["A"]["voice"] == "v1"
    r = client.post(f"/api/jobs/{jid}/render", json={})
    assert r.status_code == 412 and "not configured" in r.json()["error"]

    # with a (mocked) TTS provider the full render runs: align, mix, mux with the original stream copied
    s.elevenlabs_api_key = "el-test"
    tones = iter([_tone(tmp_path / "l1.mp3", 2.0, 500), _tone(tmp_path / "l2.mp3", 11.5, 700)])
    monkeypatch.setattr(tts_p, "synthesize", lambda *a, **k: next(tones).read_bytes())
    r = client.post(f"/api/jobs/{jid}/render", json={"tts_provider": "elevenlabs", "lipsync": {"enabled": True}})
    assert r.status_code == 200, r.text
    job = _wait(client, jid, ("done", "error"))
    assert job["status"] == "done", job["error"]
    assert job["stages"]["lipsync"]["status"] == "not_configured"
    assert any("NOT lip-synced" in w for w in job["warnings"])
    fits = {sg["id"]: sg["fit"]["status"] for sg in job["segments"]}
    assert fits[1] == "ok" and fits[2] == "sped_up"
    final = Path(s.jobs_dir / jid / "final.mp4")
    info = media.probe(final)
    assert (info["width"], info["height"]) == (640, 360) and abs(info["duration"] - 16) < 0.3
    assert job["outputs"]["video_mode"] == "copy"
    r = client.get(f"/api/jobs/{jid}/files/final.mp4?download=1")
    assert r.status_code == 200 and "clip-kreyol.mp4" in r.headers["content-disposition"]

    # delete removes everything
    assert client.delete(f"/api/jobs/{jid}").status_code == 200
    assert not (s.jobs_dir / jid).exists()


def test_password_protects_everything(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from kreyoldub.app import create_app

    s = _settings(tmp_path, monkeypatch, KREYOLDUB_PASSWORD="kreyol-secret")
    c = TestClient(create_app(s))
    assert c.get("/api/jobs").status_code == 401
    assert "Sign in" in c.get("/").text
    assert c.post("/api/login", json={"password": "nope"}).status_code == 401
    assert c.post("/api/login", json={"password": "kreyol-secret"}).status_code == 200
    assert c.get("/api/jobs").status_code == 200


def test_clone_requires_consent(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from kreyoldub.app import create_app

    c = TestClient(create_app(_settings(tmp_path, monkeypatch, ELEVENLABS_API_KEY="el-test")))
    r = c.post("/api/voices/clone", data={"name": "X", "speaker_name": "Jean"},
               files={"files": ("a.mp3", b"123", "audio/mpeg")})
    assert r.status_code == 400 and "permission" in r.json()["error"]


# ---------------- robustness ----------------

def test_speech_regions_find_speech_and_split_long():
    sr = media.SR
    x = np.zeros(sr * 30, np.float32)
    t_ = np.arange(sr * 2) / sr
    x[sr * 2:sr * 4] = 0.3 * np.sin(2 * np.pi * 200 * t_)          # 2-4 s
    long = np.arange(sr * 20) / sr
    x[sr * 8:sr * 28] = 0.3 * np.sin(2 * np.pi * 200 * long) * (0.4 + 0.6 * (np.sin(2 * np.pi * 0.25 * long) > -0.9))
    regs = media.speech_regions(x)
    assert abs(regs[0][0] - 1.88) < 0.1 and abs(regs[0][1] - 4.12) < 0.1
    assert all(b - a <= 12.5 for a, b in regs) and len(regs) >= 3


def test_whisper_retired_falls_back_to_region_transcription(tmp_path, monkeypatch):
    s = _settings(tmp_path, monkeypatch, OPENAI_API_KEY="sk-test")
    wav = tmp_path / "v.wav"
    x = np.zeros((2, media.SR * 6), np.float32)
    x[:, media.SR:media.SR * 3] = 0.3 * np.sin(2 * np.pi * 200 * np.arange(media.SR * 2) / media.SR)
    media.save_wav(x, wav)
    models = []

    def fake(method, url, **kw):
        if url.endswith("/models"):
            return FakeResp(body={"data": [{"id": "whisper-1"}, {"id": "gpt-transcribe"}]})
        model = dict(kw["data"])["model"]
        models.append(model)
        if model == "whisper-1":
            return FakeResp(404, {"error": {"message": "The model whisper-1 has been deprecated"}})
        return FakeResp(body={"text": "Bonjour à tous"})
    monkeypatch.setattr("requests.request", fake)
    res = stt_p.transcribe(s, _tone(tmp_path / "a.mp3", 1), vad_source=wav)
    assert models[0] == "whisper-1" and models[1] == "gpt-transcribe"
    assert res["segments"][0]["text"] == "Bonjour à tous" and 0.8 < res["segments"][0]["start"] < 1.0


def test_auto_stt_prefers_scribe_and_falls_back_to_openai(tmp_path, monkeypatch):
    s = _settings(tmp_path, monkeypatch, OPENAI_API_KEY="sk", ELEVENLABS_API_KEY="el")
    calls = []

    def fake(method, url, **kw):
        calls.append(url)
        if "elevenlabs" in url:
            return FakeResp(402, {"detail": {"message": "quota"}})
        if url.endswith("/models"):
            return FakeResp(body={"data": []})
        return FakeResp(body={"language": "french", "segments": [{"start": 0, "end": 1, "text": "Salut"}]})
    monkeypatch.setattr("requests.request", fake)
    res = stt_p.transcribe(s, _tone(tmp_path / "a.mp3", 1))
    assert "speech-to-text" in calls[0] and res["provider"] == "openai" and "Fell back" in res["notes"][0]


def test_translation_retries_incomplete_json_and_picks_available_model(tmp_path, monkeypatch):
    s = _settings(tmp_path, monkeypatch, OPENAI_API_KEY="sk", OPENAI_TRANSLATE_MODEL="gpt-retired")
    segs = [{"id": 1, "start": 0, "end": 2, "text": "Hi"}, {"id": 2, "start": 2, "end": 4, "text": "Bye"}]
    answers = iter(['{"segments":[{"id":1,"kreyol":"Alo"}]}',
                    '{"source_language":"English","segments":[{"id":1,"kreyol":"Alo"},{"id":2,"kreyol":"Babay"}]}'])
    used = []

    def fake(method, url, **kw):
        if url.endswith("/models"):
            return FakeResp(body={"data": [{"id": "gpt-4.1"}, {"id": "gpt-4o-mini-tts"}, {"id": "whisper-1"}]})
        used.append(kw["json"]["model"])
        return FakeResp(body={"choices": [{"message": {"content": next(answers)}}]})
    monkeypatch.setattr("requests.request", fake)
    from kreyoldub.providers import openai_models
    openai_models._cache.clear()
    res = translate_p.translate(s, segs, "English")
    assert res["lines"] == {1: "Alo", 2: "Babay"} and used == ["gpt-4.1", "gpt-4.1"]
    openai_models._cache.clear()


def test_tts_retries_without_optional_fields(tmp_path, monkeypatch):
    s = _settings(tmp_path, monkeypatch, ELEVENLABS_API_KEY="el", ELEVENLABS_TTS_MODEL="eleven_multilingual_v2",
                  ELEVENLABS_LANGUAGE_CODE="ht")
    bodies = []

    def fake(method, url, **kw):
        bodies.append(dict(kw["json"]))
        if len(bodies) == 1:
            return FakeResp(400, {"detail": {"message": "unsupported language_code"}})
        return FakeResp(content=b"a" * 1000)
    monkeypatch.setattr("requests.request", fake)
    tts_p.synthesize(s, "elevenlabs", text="Bonswa", voice="v", previous_text="x")
    assert "language_code" in bodies[0] and "language_code" not in bodies[1] and "previous_text" not in bodies[1]


def test_sync_noop_is_reported(tmp_path, monkeypatch):
    s = _settings(tmp_path, monkeypatch, SYNC_API_KEY="k")
    v, a = _video(tmp_path / "v.mp4", 1), _tone(tmp_path / "a.wav", 1)
    monkeypatch.setattr("requests.request", lambda m, u, **kw: FakeResp(body={"id": "g", "status": "NO_OP"}))
    from kreyoldub.providers import ProviderError
    with pytest.raises(ProviderError, match="no clear face"):
        lipsync_p.lipsync(s, v, a, tmp_path / "o.mp4", poll_s=0)


def test_interrupted_jobs_are_recovered(tmp_path, monkeypatch):
    from kreyoldub.jobs import JobStore

    s = _settings(tmp_path, monkeypatch)
    store = JobStore(s)
    job = store.create("c.mp4", lambda p: p.write_bytes(_video(tmp_path / "c.mp4", 16).read_bytes()))
    store.update(job["id"], lambda j: (j.update(status="rendering"), j["stages"]["voice"].update(status="running")))
    JobStore(s)  # simulates a restart
    j = store.load(job["id"])
    assert j["status"] == "review" and "restart" in j["error"] and j["stages"]["voice"]["status"] == "error"


def test_diagnostics_reports_each_service(tmp_path, monkeypatch):
    from kreyoldub import diagnostics
    from kreyoldub.providers import openai_models

    openai_models._cache.clear()
    s = _settings(tmp_path, monkeypatch, OPENAI_API_KEY="sk", ELEVENLABS_API_KEY="bad")

    def fake(method, url, **kw):
        if url.endswith("/models"):
            return FakeResp(body={"data": [{"id": "gpt-4.1"}, {"id": "whisper-1"}, {"id": "gpt-4o-mini-tts"}]})
        return FakeResp(401, {"detail": {"message": "invalid api key"}})
    monkeypatch.setattr("requests.request", fake)
    r = diagnostics.run(s)
    assert r["openai"]["ok"] is True and r["openai"]["models"]["translation"] == "gpt-4.1"
    assert r["elevenlabs"]["ok"] is False and "401" in r["elevenlabs"]["detail"]
    assert r["sync"]["configured"] is False and r["local"]["ok"] is True
    openai_models._cache.clear()
