"""Every environment read for Auto Edit (beta). Nothing else reads these variables.

Each reader is evaluated on call (no import-time caching), so tests and a changed deploy see the new value.
Unknown or malformed values fall back to the default: a typo must never stop clips rendering.
"""

from __future__ import annotations

import math
import os
from pathlib import Path

# backend/music in a checkout, /app/music in the image (this file is /app/src/auto_edit/env.py there).
_DEFAULT_MUSIC_DIR = Path(__file__).resolve().parents[2] / "music"
DEFAULT_MAX_CLIP_SECONDS = 180.0
DEFAULT_MAX_TRACK_MB = 20.0
DEFAULT_MUSIC_GAIN_DB = -20.0
DEFAULT_DUCK_RATIO = 8.0
DEFAULT_RENDER_TIMEOUT_SECONDS = 300


def _text(name: str) -> str:
    return (os.getenv(name) or "").strip()


def _bool(name: str) -> bool:
    return _text(name).lower() in {"1", "true", "yes", "on"}


def _number(name: str, default: float) -> float:
    try:
        value = float(_text(name))
    except ValueError:
        return default
    return value if math.isfinite(value) else default


def _positive_float(name: str, default: float) -> float:
    value = _number(name, default)
    return value if value > 0 else default


def auto_edit_beta() -> bool:
    """``AUTO_EDIT_BETA``: off unless explicitly enabled. Off means no UI, no request parsing, no render path."""
    return _bool("AUTO_EDIT_BETA")


def music_dir() -> Path:
    """``AUTO_EDIT_MUSIC_DIR``: the folder the operator fills with licensed tracks. Uploads land in its ``uploads`` subfolder."""
    explicit = _text("AUTO_EDIT_MUSIC_DIR")
    return Path(explicit) if explicit else _DEFAULT_MUSIC_DIR


def max_clip_seconds() -> float:
    """Clips longer than this skip Auto Edit music rather than holding the render worker."""
    return _positive_float("AUTO_EDIT_MAX_CLIP_SECONDS", DEFAULT_MAX_CLIP_SECONDS)


def max_track_mb() -> float:
    return _positive_float("AUTO_EDIT_MAX_TRACK_MB", DEFAULT_MAX_TRACK_MB)


def music_gain_db() -> float:
    """Base bed level under the clip audio (before ducking and loudness normalization)."""
    return _number("AUTO_EDIT_MUSIC_GAIN_DB", DEFAULT_MUSIC_GAIN_DB)


def duck_ratio() -> float:
    """How hard speech pushes the bed down (``sidechaincompress`` ratio)."""
    return _positive_float("AUTO_EDIT_DUCK_RATIO", DEFAULT_DUCK_RATIO)


def render_timeout_seconds() -> int:
    return int(_positive_float("AUTO_EDIT_RENDER_TIMEOUT_SECONDS", DEFAULT_RENDER_TIMEOUT_SECONDS))
