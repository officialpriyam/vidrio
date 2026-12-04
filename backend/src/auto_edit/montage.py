"""A bounded montage from the job's finished clips."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from ..media.ffmpeg import run_ffmpeg_command
from ..media_storage import MediaStorage
from . import env
from .probe import probe_clip

logger = logging.getLogger(__name__)
MAX_SECONDS = 120.0
MAX_TOTAL_BYTES = 500 * 1024 * 1024


def plan_montage(clips: list[tuple[float, bool]]) -> list[dict]:
    remaining = MAX_SECONDS
    entries = []
    for index, (duration, audio) in enumerate(clips[:4]):
        length = round(min(remaining, duration, 45.0), 3)
        if length < 1:
            continue
        entries.append({"clip": index + 1, "start": round(MAX_SECONDS - remaining, 3),
                        "duration": length, "has_audio": audio, "transition": "fade",
                        "transition_seconds": 0.18, "reason": "Join the chosen clips in generation order"})
        remaining -= length
    return entries if len(entries) >= 2 else []


def build_montage_command(inputs: list[Path], plan: list[dict], output: Path) -> list[str]:
    args = ["ffmpeg", "-y", "-filter_complex_threads", "1"]
    filters = []
    streams = []
    for i, entry in enumerate(plan):
        args.extend(["-i", str(inputs[entry["clip"] - 1])])
        duration, fade = entry["duration"], entry["transition_seconds"]
        filters.append(
            f"[{i}:v]scale=540:960:force_original_aspect_ratio=decrease:force_divisible_by=2,"
            f"pad=540:960:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,format=yuv420p,"
            f"trim=duration={duration},setpts=PTS-STARTPTS,fade=t=in:d={fade},"
            f"fade=t=out:st={round(duration-fade, 3)}:d={fade}[v{i}]"
        )
        audio = f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,apad" if entry["has_audio"] else "anullsrc=r=48000:cl=stereo"
        filters.append(f"{audio},atrim=duration={duration},asetpts=PTS-STARTPTS[a{i}]")
        streams.append(f"[v{i}][a{i}]")
    filters.append(f"{''.join(streams)}concat=n={len(plan)}:v=1:a=1[v][a]")
    return args + [
        "-filter_complex", ";".join(filters), "-map", "[v]", "-map", "[a]", "-c:v", "libx264",
        "-preset", "veryfast", "-crf", "21", "-threads", "2", "-c:a", "aac", "-movflags", "+faststart", str(output),
    ]


def render_montage(references: list[str], output: Path) -> float | None:
    started = perf_counter()
    if not env.auto_edit_beta() or len(references) < 2:
        return None
    try:
        storage = MediaStorage()
        paths = [storage.local_path(reference) for reference in references[:4]]
        if sum(path.stat().st_size for path in paths) > MAX_TOTAL_BYTES:
            logger.info("auto_edit_montage_skipped reason=input_size")
            return None
        plan = plan_montage([probe_clip(path) for path in paths])
        if not plan:
            return None
        planned = perf_counter()
        sidecar = output.with_suffix(".autoedit.json")
        with TemporaryDirectory(prefix=".montage-", dir=output.parent) as folder:
            rendered = Path(folder) / output.name
            edit_plan = rendered.with_suffix(".autoedit.json")
            edit_plan.write_text(json.dumps({"version": 1, "montage": plan}, indent=2), encoding="utf-8")
            result = run_ffmpeg_command(build_montage_command(paths, plan, rendered), timeout=env.render_timeout_seconds())
            if result.returncode != 0 or not rendered.is_file() or not rendered.stat().st_size:
                raise RuntimeError("FFmpeg did not produce the montage")
            edit_plan.replace(sidecar)
            rendered.replace(output)
        logger.info("auto_edit_montage_applied plan_ms=%.0f render_ms=%.0f", (planned-started)*1000, (perf_counter()-planned)*1000)
        return round(sum(entry["duration"] for entry in plan), 3)
    except Exception:
        logger.exception("auto_edit_montage_failed total_ms=%.0f", (perf_counter()-started)*1000)
        return None
