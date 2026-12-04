"""Media probes for Auto Edit: duration and speech presence.

``ffprobe`` is used when the deployment has it (every ffmpeg image does). Some trimmed local bundles ship only
``ffmpeg``; for those, the same facts are read from ``ffmpeg -i``'s banner, which costs no decoding.
"""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

from ..media.ffmpeg import ffprobe_duration, ffprobe_has_audio

_DURATION = re.compile(r"Duration:\s*(\d+):(\d{2}):(\d{2}(?:\.\d+)?)")
_HAS_AUDIO = re.compile(r"Stream #\d+:\d+.*: Audio:")
_PROBE_TIMEOUT_SECONDS = 60


def _ffmpeg_banner(video_path: Path) -> str:
    result = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(video_path)],
        capture_output=True,
        text=True,
        timeout=_PROBE_TIMEOUT_SECONDS,
    )
    # ffmpeg exits 1 for "no output file" after printing the input's streams, which is all this needs.
    return result.stderr or ""


def probe_clip(video_path: Path) -> tuple[float, bool]:
    """``(seconds, has_audio)``. Raises when neither probe can read the file."""
    if shutil.which("ffprobe"):
        return ffprobe_duration(video_path), ffprobe_has_audio(video_path)
    banner = _ffmpeg_banner(video_path)
    match = _DURATION.search(banner)
    if match is None:
        raise RuntimeError(f"Unable to read duration for {video_path.name}")
    hours, minutes, seconds = match.groups()
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds), bool(_HAS_AUDIO.search(banner))
