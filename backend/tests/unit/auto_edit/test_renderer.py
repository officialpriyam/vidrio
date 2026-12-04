"""Auto Edit music renderer: filter graph shape, and a real FFmpeg pass over a short generated clip.

The FFmpeg tests are skipped when the binary is absent, like the other media tests.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from src.auto_edit import env, service
from src.auto_edit.contracts import AutoEditSettings
from src.auto_edit.library import Track
from src.auto_edit.montage import plan_montage, render_montage
from src.auto_edit.planner import plan_music
from src.auto_edit.probe import probe_clip
from src.auto_edit.renderer import build_filter
from src.auto_edit.visual import plan_effects
from src.media.ffmpeg import ffprobe_video_size

pytestmark = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg is not on PATH")

TRACK = Track(id="lofi", label="Lofi", path=Path("/music/lofi.wav"), size_bytes=1)


def _hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _make_clip(path: Path, *, seconds: float = 2.0, audio: bool = True) -> None:
    command = ["ffmpeg", "-y", "-f", "lavfi", "-i", f"testsrc=size=320x568:rate=30:duration={seconds}"]
    if audio:
        command += ["-f", "lavfi", "-i", f"sine=frequency=440:duration={seconds}"]
    command += ["-c:v", "libx264", "-pix_fmt", "yuv420p"]
    command += ["-c:a", "aac", "-shortest"] if audio else ["-an"]
    subprocess.run(command + [str(path)], check=True, capture_output=True)


def _make_track(path: Path, seconds: float = 1.0) -> None:
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi", "-i", f"sine=frequency=220:duration={seconds}", str(path)],
        check=True, capture_output=True,
    )


def test_filter_ducks_under_speech_and_normalizes_loudness():
    plan = plan_music(TRACK, 30.0)
    speech = build_filter(plan, has_speech=True)
    assert "sidechaincompress" in speech
    assert "amix=inputs=2:duration=first" in speech
    assert "normalize=0" in speech
    assert "loudnorm=I=-14" in speech
    assert f"volume={plan.gain_db}dB" in speech
    assert "afade=t=in" in speech and "afade=t=out" in speech


def test_filter_omits_the_sidechain_without_speech():
    plan = plan_music(TRACK, 10.0)
    silent = build_filter(plan, has_speech=False)
    assert "sidechaincompress" not in silent
    assert "loudnorm=I=-14" in silent


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    music = tmp_path / "music"
    music.mkdir()
    _make_track(music / "lofi.wav")
    monkeypatch.setenv("AUTO_EDIT_MUSIC_DIR", str(music))
    monkeypatch.setattr(env, "auto_edit_beta", lambda: True)
    return tmp_path


def test_service_mixes_music_and_records_the_plan(workspace):
    clip = workspace / "clip.mp4"
    _make_clip(clip)
    before = _hash(clip)

    assert service.apply_music(clip, AutoEditSettings(music=True), seed="task-1:0") is True

    assert _hash(clip) != before
    seconds, has_speech = probe_clip(clip)
    assert abs(seconds - 2.0) < 0.4
    assert has_speech is True
    sidecar = json.loads((workspace / "clip.autoedit.json").read_text(encoding="utf-8"))
    assert sidecar["music"]["track_id"] == "lofi"
    assert sidecar["ducked"] is True
    assert sidecar["loudness_normalized"] is True


def test_service_mixes_music_into_a_silent_clip(workspace):
    clip = workspace / "silent.mp4"
    _make_clip(clip, audio=False)
    assert service.apply_music(clip, AutoEditSettings(music=True), seed="task-1:1") is True
    sidecar = json.loads((workspace / "silent.autoedit.json").read_text(encoding="utf-8"))
    assert sidecar["ducked"] is False


def test_failure_keeps_the_original_clip(workspace):
    clip = workspace / "clip.mp4"
    _make_clip(clip)
    before = _hash(clip)

    assert service.apply_music(clip, AutoEditSettings(music=True, music_track="missing"), seed="x") is False
    assert _hash(clip) == before
    assert not (workspace / "clip.autoedit.json").exists()


def test_off_or_beta_off_never_touches_the_clip(workspace, monkeypatch):
    clip = workspace / "clip.mp4"
    _make_clip(clip)
    before = _hash(clip)

    assert service.apply_music(clip, AutoEditSettings(), seed="x") is False
    monkeypatch.setattr(env, "auto_edit_beta", lambda: False)
    assert service.apply_music(clip, AutoEditSettings(music=True), seed="x") is False
    assert _hash(clip) == before


def test_plan_write_failure_leaves_clip_untouched(workspace, monkeypatch):
    clip = workspace / "clip.mp4"
    _make_clip(clip)
    before = _hash(clip)

    def fail(*args, **kwargs):
        raise OSError("plan write failed")

    monkeypatch.setattr(service, "_write_sidecar", fail)
    assert service.apply_music(clip, AutoEditSettings(music=True), seed="test") is False
    assert _hash(clip) == before
    assert not clip.with_suffix(".autoedit.json").exists()


def test_effects_plan_uses_intensity_and_skips_missing_automatic_cues():
    assert plan_effects(6, "low", automatic=True) == []
    actions = plan_effects(6, "high", text="That is GREAT!", automatic=True, energy=-15)
    assert actions[0]["type"] == "punch_in"
    assert 0 <= actions[0]["start"] < 6


def test_effects_render_with_music_and_save_both_plans(workspace):
    clip = workspace / "visual.mp4"
    _make_clip(clip)
    assert service.apply_music(clip, AutoEditSettings(music=True, effects="medium"), seed="test", text="That is GREAT!")
    result = json.loads(clip.with_suffix(".autoedit.json").read_text(encoding="utf-8"))
    assert result["music"]["track_id"] == "lofi"
    assert {item["type"] for item in result["effects"]} == {"fade_in", "fade_out", "color", "punch_in"}
    assert ffprobe_video_size(clip) == (320, 568)


def test_montage_bounds_and_real_render(workspace, monkeypatch):
    monkeypatch.setenv("MEDIA_STORAGE", "local")
    lengths = plan_montage([(80, True)] * 6)
    assert len(lengths) == 3
    assert sum(part["duration"] for part in lengths) == 120
    first, second = (workspace / f"source-{i}.mp4" for i in range(2))
    _make_clip(first)
    _make_clip(second, audio=False)
    target = workspace / "montage.mp4"
    assert render_montage([str(first), str(second)], target) == 4
    assert ffprobe_video_size(target) == (540, 960)
    assert probe_clip(target)[1] is True
    assert len(json.loads(target.with_suffix(".autoedit.json").read_text(encoding="utf-8"))["montage"]) == 2
