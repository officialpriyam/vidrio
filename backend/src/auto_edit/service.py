"""Auto Edit music service (beta): plan, render and record one clip's music bed.

Called from the render loop after a clip exists. Every failure is logged and swallowed: Auto Edit is best-effort,
so a missing track, a broken file or a failed mix leaves the original clip exactly as it was and the task
succeeds. Stage timings are logged for the operator.
"""

from __future__ import annotations

import json
import logging
import time
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory

from . import env, library
from .contracts import AutoEditSettings
from .planner import MusicPlan, pick_track, plan_music
from .probe import probe_clip
from .renderer import render_music
from .visual import audio_cues, plan_effects, render_effects

logger = logging.getLogger(__name__)


def _sidecar_path(clip_path: Path) -> Path:
    return clip_path.with_suffix(".autoedit.json")


def _write_sidecar(clip_path: Path, plan: MusicPlan | None, *, has_speech: bool, effects: list[dict] | None = None) -> None:
    payload = {"version": 1}
    if plan:
        payload.update(music=plan.to_json(), ducked=bool(has_speech and plan.duck), loudness_normalized=True)
    if effects:
        payload["effects"] = effects
    sidecar = _sidecar_path(clip_path)
    temporary = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=sidecar.parent, delete=False) as staged:
            temporary = Path(staged.name)
            json.dump(payload, staged, indent=2)
        temporary.replace(sidecar)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def apply_music(clip_path: Path, settings: AutoEditSettings, *, seed: str, text: str = "") -> bool:
    """Apply the requested per-clip edits in place, keeping the original on failure."""
    started = time.perf_counter()
    if not env.auto_edit_beta() or not (settings.music or settings.effects != "off"):
        return False
    stage = "scan"
    sidecar_written = False
    try:
        scan_started = time.perf_counter()
        tracks = library.scan() if settings.music else []
        scan_seconds = time.perf_counter() - scan_started
        stage = "plan"
        plan_started = time.perf_counter()
        duration, has_speech = probe_clip(clip_path)
        if duration <= 0 or duration > env.max_clip_seconds():
            logger.info("auto_edit_music_skipped reason=duration seed=%s seconds=%.3f", seed, duration)
            return False
        energy, pauses = audio_cues(clip_path) if settings.when_needed and has_speech else (None, ())
        use_music = settings.music and (not settings.when_needed or not has_speech or bool(pauses))
        track = pick_track(tracks, settings.music_track, seed=seed) if use_music else None
        if use_music and track is None:
            logger.info("auto_edit_music_skipped reason=%s seed=%s", "no_track" if not tracks else "unknown_track", seed)
            return False
        plan = plan_music(track, duration) if track else None
        effects = plan_effects(duration, settings.effects, text=text, automatic=settings.when_needed, energy=energy, pauses=pauses)
        if not plan and not effects:
            return False
        plan_seconds = time.perf_counter() - plan_started
        stage = "record_plan"
        _write_sidecar(clip_path, plan, has_speech=has_speech, effects=effects)
        sidecar_written = True
        stage = "render"
        render_started = time.perf_counter()
        if effects:
            with TemporaryDirectory(prefix=".auto-edit-", dir=clip_path.parent) as staging:
                output = Path(staging) / clip_path.name
                render_effects(clip_path, output, effects)
                if plan and track:
                    render_music(output, track.path, plan, has_speech=has_speech)
                output.replace(clip_path)
        elif plan and track:
            render_music(clip_path, track.path, plan, has_speech=has_speech)
        render_seconds = time.perf_counter() - render_started
        logger.info(
            "auto_edit_applied seed=%s clip_seconds=%.3f track=%s effects=%s scan_ms=%.0f plan_ms=%.0f render_ms=%.0f",
            seed, duration, track.id if track else None, len(effects), scan_seconds * 1000, plan_seconds * 1000, render_seconds * 1000,
        )
        return True
    except Exception:  # best-effort: the job keeps its original clip
        if sidecar_written:
            try:
                _sidecar_path(clip_path).unlink(missing_ok=True)
            except OSError:
                logger.warning("auto_edit_plan_cleanup_failed")
        logger.exception(
            "auto_edit_music_failed stage=%s seed=%s total_ms=%.0f",
            stage, seed, (time.perf_counter() - started) * 1000,
        )
        return False
