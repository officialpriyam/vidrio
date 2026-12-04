"""Plan and render a restrained set of visual effects."""

from __future__ import annotations

import re
from pathlib import Path

from ..media.ffmpeg import ffprobe_video_size, run_ffmpeg_command
from . import env

_EMPHASIS = re.compile(r"\b[A-Z]{3,}\b|[!?]")
_PAUSE = re.compile(r"silence_start:\s*(\d+(?:\.\d+)?)")
_ENERGY = re.compile(r"mean_volume:\s*(-?\d+(?:\.\d+)?) dB")
_STRENGTH = {"low": (0.14, 1.03, 1.0), "medium": (0.20, 1.06, 1.04), "high": (0.26, 1.09, 1.08)}


def audio_cues(path: Path) -> tuple[float | None, tuple[float, ...]]:
    result = run_ffmpeg_command(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vn", "-af",
         "silencedetect=noise=-35dB:d=0.4,volumedetect", "-f", "null", "-"],
        timeout=env.render_timeout_seconds(),
    )
    log = result.stderr or ""
    if isinstance(log, bytes):
        log = log.decode(errors="replace")
    level = _ENERGY.search(log)
    return (float(level.group(1)) if level else None, tuple(float(match) for match in _PAUSE.findall(log)))


def plan_effects(duration: float, intensity: str, *, text: str = "", automatic: bool = False,
                 energy: float | None = None, pauses: tuple[float, ...] = ()) -> list[dict]:
    if intensity == "off" or duration < 1.0:
        return []
    fade, zoom, color = _STRENGTH[intensity]
    emphasis = _EMPHASIS.search(text)
    if automatic and energy is None and not emphasis and not pauses:
        return []
    actions: list[dict] = []
    if not automatic or any(p < 0.35 or p >= duration - 0.7 for p in pauses):
        actions.extend([
            {"type": "fade_in", "start": 0, "duration": fade, "reason": "Clip opening"},
            {"type": "fade_out", "start": round(duration - fade, 3), "duration": fade, "reason": "Clip ending"},
        ])
    if not automatic and color > 1:
        actions.append({"type": "color", "start": 0, "duration": duration, "saturation": color, "reason": "Selected intensity"})
    if emphasis and (energy is None or energy > -40):
        position = duration * emphasis.start() / max(1, len(text))
        actions.append({"type": "punch_in", "start": round(max(fade, min(position, duration - 0.9)), 3),
                        "duration": 0.55, "zoom": zoom, "reason": "Estimated position of transcript emphasis"})
    return actions


def render_effects(path: Path, output: Path, actions: list[dict]) -> None:
    filters = []
    punch = next((item for item in actions if item["type"] == "punch_in"), None)
    if punch:
        width, height = ffprobe_video_size(path)
        start = punch["start"]
        end = round(start + punch["duration"], 3)
        filters.append(
            f"zoompan=z='if(between(it,{start},{end}),{punch['zoom']},1)':"
            f"x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s={width}x{height}:fps=30"
        )
    for action in actions:
        if action["type"] == "fade_in":
            filters.append(f"fade=t=in:st=0:d={action['duration']}")
        elif action["type"] == "fade_out":
            filters.append(f"fade=t=out:st={action['start']}:d={action['duration']}")
        elif action["type"] == "color":
            filters.append(f"eq=saturation={action['saturation']}")
    result = run_ffmpeg_command(
        ["ffmpeg", "-y", "-i", str(path), "-vf", ",".join(filters), "-map", "0:v:0", "-map", "0:a?",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "copy", "-movflags", "+faststart", str(output)],
        timeout=env.render_timeout_seconds(),
    )
    if result.returncode != 0 or not output.is_file() or output.stat().st_size == 0:
        raise RuntimeError("FFmpeg did not produce the visual edit")
