"""Auto Edit music planning (beta): a declarative, path-free plan the renderer applies.

Planning is pure (no I/O, no ffmpeg). The plan names a library track by id and every level, fade and loudness
target; the renderer resolves both the clip and the track on the machine that renders.
"""

from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass
from typing import Any, Sequence

from . import env
from .library import Track

PLAN_VERSION = 1
LOUDNESS_TARGET = {"i": -14.0, "tp": -1.5, "lra": 11.0}


@dataclass(frozen=True)
class MusicPlan:
    version: int
    track_id: str
    duration_seconds: float
    gain_db: float
    duck: bool
    duck_threshold_db: float
    duck_ratio: float
    duck_attack_ms: int
    duck_release_ms: int
    fade_in_seconds: float
    fade_out_seconds: float
    loudness_i: float
    loudness_tp: float
    loudness_lra: float

    def to_json(self) -> dict[str, Any]:
        return asdict(self)


def pick_track(tracks: Sequence[Track], requested: str, *, seed: str) -> Track | None:
    """``auto`` picks deterministically from ``seed`` (task id + clip index); an id must exist."""
    if not tracks:
        return None
    if requested and requested != "auto":
        return next((track for track in tracks if track.id == requested), None)
    digest = hashlib.sha256(seed.encode("utf-8")).digest()
    return tracks[int.from_bytes(digest[:4], "big") % len(tracks)]


def plan_music(track: Track, clip_seconds: float) -> MusicPlan:
    """A bed at a low, loudness-normalized level that ducks under speech."""
    duration = max(0.0, float(clip_seconds))
    fade_cap = duration / 4
    return MusicPlan(
        version=PLAN_VERSION,
        track_id=track.id,
        duration_seconds=round(duration, 3),
        gain_db=env.music_gain_db(),
        duck=True,
        duck_threshold_db=-26.0,
        duck_ratio=env.duck_ratio(),
        duck_attack_ms=80,
        duck_release_ms=350,
        fade_in_seconds=round(min(0.6, fade_cap), 3),
        fade_out_seconds=round(min(0.9, fade_cap), 3),
        loudness_i=LOUDNESS_TARGET["i"],
        loudness_tp=LOUDNESS_TARGET["tp"],
        loudness_lra=LOUDNESS_TARGET["lra"],
    )
