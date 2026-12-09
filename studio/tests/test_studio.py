import base64
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import studio  # noqa: E402


def test_frames_are_4n_plus_1_and_capped():
    for s in (0.1, 1, 2, 3.3, 5, 9):
        f = studio.frames_for(s)
        assert (f - 1) % 4 == 0 and 5 <= f <= studio.MAX_FRAMES
    assert studio.frames_for(5) == 121


def test_sizes_are_multiples_of_32_and_vertical_default():
    for q in studio.SIZES.values():
        for w, h in q.values():
            assert w % 32 == 0 and h % 32 == 0
    job = studio.build_job("a man walks", seed=7)
    assert (job["width"], job["height"]) == (704, 1280)
    assert job["seed"] == 7 and job["negative"] == studio.DEFAULT_NEGATIVE


def test_build_job_rejects_bad_input():
    with pytest.raises(studio.StudioError):
        studio.build_job("   ")
    with pytest.raises(studio.StudioError):
        studio.build_job("x", aspect="4:3")


def test_parse_status_and_version():
    assert studio.parse_status('u/k has status "KernelWorkerStatus.COMPLETE"') == "complete"
    assert studio.parse_status('u/k has status "KernelWorkerStatus.RUNNING"') == "running"
    assert studio.parse_status('u/k has status "KernelWorkerStatus.ERROR"\nFailure message: "x"') == "error"
    assert studio.parse_status('u/k has status "KernelWorkerStatus.CANCEL_ACKNOWLEDGED"') == "cancelled"
    assert studio.parse_version("Kernel version 12 successfully pushed.  Please check progress at ...") == 12
    assert studio.parse_version("nothing") is None


def test_metadata_is_private_gpu_internet():
    m = studio.kernel_metadata("alice")
    assert m["id"] == "alice/rea-studio-render"
    assert m["is_private"] and m["enable_gpu"] and m["enable_internet"]


def _load_runner(job):
    ns = {"__name__": "kaggle_runner_test"}
    exec(compile(studio.render_runner_script(job), "kaggle_runner.py", "exec"), ns)
    return ns


@pytest.mark.parametrize("with_image", [False, True])
def test_runner_round_trips_job_and_builds_graph(with_image):
    img = base64.b64encode(b"\xff\xd8fake").decode() if with_image else None
    job = studio.build_job('He says "hi" — 你好 \'quoted\'', seed=42, quality="preview", image_b64=img)
    ns = _load_runner(job)
    assert ns["JOB"] == job
    wf = ns["build_workflow"](job, with_image)
    # every link points at an existing node
    for node in wf.values():
        for v in node["inputs"].values():
            if isinstance(v, list):
                assert v[0] in wf
    lat = wf["8"]["inputs"]
    assert (lat["width"], lat["height"], lat["length"]) == (480, 832, 121)
    assert ("start_image" in lat) == with_image
    assert wf["9"]["inputs"]["seed"] == 42


def test_dry_run_writes_kernel_folder(tmp_path, monkeypatch):
    monkeypatch.setattr(studio, "JOBS", tmp_path / "jobs")
    monkeypatch.setenv("KAGGLE_USERNAME", "alice")
    assert studio.main(["render", "a woman smiles", "--dry-run", "--seed", "1"]) == 0
    kdirs = list((tmp_path / "jobs").glob("*/kernel"))
    assert len(kdirs) == 1
    meta = json.loads((kdirs[0] / "kernel-metadata.json").read_text())
    assert meta["code_file"] == "kaggle_runner.py"
    assert "__JOB_B64__" not in (kdirs[0] / "kaggle_runner.py").read_text()
