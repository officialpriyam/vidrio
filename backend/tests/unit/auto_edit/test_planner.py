"""Auto Edit planner: deterministic pickup, bounded fades, loudness targets. No I/O, no ffmpeg."""

from __future__ import annotations

import hashlib
from pathlib import Path

from src.auto_edit import env
from src.auto_edit.library import Track
from src.auto_edit.planner import plan_music, pick_track


def _tracks(count: int = 4) -> list[Track]:
    return [Track(id=f"track-{index}", label=f"Track {index}", path=Path(f"/music/{index}.mp3"), size_bytes=10)
            for index in range(count)]


def test_auto_pick_is_stable_and_matches_the_digest():
    tracks = _tracks()
    seed = "task-1:2"
    digest = hashlib.sha256(seed.encode()).digest()
    expected = tracks[int.from_bytes(digest[:4], "big") % len(tracks)]
    assert pick_track(tracks, "auto", seed=seed) is expected
    assert pick_track(tracks, "auto", seed=seed) is expected


def test_explicit_track_must_exist():
    tracks = _tracks()
    assert pick_track(tracks, "track-2", seed="x").id == "track-2"
    assert pick_track(tracks, "missing", seed="x") is None
    assert pick_track([], "auto", seed="x") is None


def test_plan_uses_the_low_gain_the_configured_duck_and_normalizes_loudness(monkeypatch):
    monkeypatch.setenv("AUTO_EDIT_MUSIC_GAIN_DB", "-18")
    monkeypatch.setenv("AUTO_EDIT_DUCK_RATIO", "6")
    plan = plan_music(_tracks()[0], 42.0)
    assert plan.track_id == "track-0"
    assert plan.duration_seconds == 42.0
    assert plan.gain_db == -18.0
    assert plan.duck is True
    assert plan.duck_ratio == 6.0
    assert (plan.loudness_i, plan.loudness_tp, plan.loudness_lra) == (-14.0, -1.5, 11.0)
    assert plan.fade_in_seconds <= 0.6
    assert plan.fade_out_seconds <= 0.9


def test_fades_shrink_for_very_short_clips():
    plan = plan_music(_tracks()[0], 1.0)
    assert plan.fade_in_seconds == 0.25
    assert plan.fade_out_seconds == 0.25
    assert plan_music(_tracks()[0], -5).duration_seconds == 0.0


def test_duck_defaults_are_the_documented_ones(monkeypatch):
    monkeypatch.delenv("AUTO_EDIT_MUSIC_GAIN_DB", raising=False)
    monkeypatch.delenv("AUTO_EDIT_DUCK_RATIO", raising=False)
    plan = plan_music(_tracks()[0], 30.0)
    assert plan.gain_db == env.DEFAULT_MUSIC_GAIN_DB == -20.0
    assert plan.duck_ratio == env.DEFAULT_DUCK_RATIO == 8.0
