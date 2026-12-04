"""Auto Edit music renderer (beta): applies a ``MusicPlan`` to a finished clip with FFmpeg.

One post-pass over the rendered file: the video stream is copied, the audio is rebuilt as speech + a ducked bed,
then loudness-normalized. The result replaces the clip atomically, so a failed render leaves the original intact.
"""

from __future__ import annotations

import logging
import os
import uuid
from pathlib import Path

from ..media.ffmpeg import run_ffmpeg_command
from . import env
from .planner import MusicPlan

logger = logging.getLogger(__name__)

_AUDIO_FORMAT = "aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo"


def _db_to_linear(db: float) -> float:
    return round(10 ** (db / 20), 5)


def _fades(plan: MusicPlan) -> str:
    parts = []
    if plan.fade_in_seconds > 0:
        parts.append(f"afade=t=in:st=0:d={plan.fade_in_seconds}")
    if plan.fade_out_seconds > 0:
        start = max(0.0, plan.duration_seconds - plan.fade_out_seconds)
        parts.append(f"afade=t=out:st={round(start, 3)}:d={plan.fade_out_seconds}")
    return "".join(f",{part}" for part in parts)


def build_filter(plan: MusicPlan, *, has_speech: bool) -> str:
    """The filter graph for ``plan``. Speech (when present) drives a sidechain compressor over the bed."""
    duration = max(0.0, plan.duration_seconds)
    bed = (
        f"[1:a]{_AUDIO_FORMAT},atrim=duration={duration},asetpts=PTS-STARTPTS,"
        f"volume={plan.gain_db}dB{_fades(plan)}[bed]"
    )
    loudness = f"loudnorm=I={plan.loudness_i}:TP={plan.loudness_tp}:LRA={plan.loudness_lra}"
    if not has_speech or not plan.duck:
        return f"{bed};[bed]{loudness}[aout]"
    return (
        f"{bed};"
        f"[bed][0:a]sidechaincompress=threshold={_db_to_linear(plan.duck_threshold_db)}"
        f":ratio={plan.duck_ratio}:attack={plan.duck_attack_ms}:release={plan.duck_release_ms}[duck];"
        f"[0:a][duck]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[mix];"
        f"[mix]{loudness}[aout]"
    )


def build_command(clip_path: Path, track_path: Path, plan: MusicPlan, output_path: Path, *, has_speech: bool) -> list[str]:
    return [
        "ffmpeg", "-y",
        "-i", str(clip_path),
        "-stream_loop", "-1", "-i", str(track_path),
        "-filter_complex", build_filter(plan, has_speech=has_speech),
        "-map", "0:v:0", "-map", "[aout]",
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart",
        str(output_path),
    ]


def render_music(clip_path: Path, track_path: Path, plan: MusicPlan, *, has_speech: bool) -> None:
    """Render ``plan`` over ``clip_path`` in place. Raises on failure; the original file is untouched then."""
    if not clip_path.is_file():
        raise FileNotFoundError(f"Clip not found: {clip_path}")
    if not track_path.is_file():
        raise FileNotFoundError(f"Music track not found: {track_path}")
    output_path = clip_path.with_name(f".{clip_path.stem}.autoedit-{uuid.uuid4().hex}{clip_path.suffix}")
    try:
        result = run_ffmpeg_command(
            build_command(clip_path, track_path, plan, output_path, has_speech=has_speech),
            timeout=env.render_timeout_seconds(),
        )
        if result.returncode != 0 or not output_path.is_file() or output_path.stat().st_size == 0:
            raise RuntimeError("FFmpeg did not produce the music mix")
        os.replace(output_path, clip_path)
    finally:
        if output_path.exists():
            try:
                output_path.unlink()
            except OSError:
                logger.warning("auto_edit_temp_cleanup_failed name=%s", output_path.name)
