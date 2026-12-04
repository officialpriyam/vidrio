"""The operator's music folder: discovery and uploads (beta).

Tracks come from ``AUTO_EDIT_MUSIC_DIR`` (files the user supplies) and its ``uploads`` subfolder (files added in
the app). Nothing is bundled with the repository. Ids are stable, path-free slugs so a stored edit plan never
contains a machine path; the renderer resolves an id back to the file on the machine that renders.
"""

from __future__ import annotations

import logging
import re
import uuid
from dataclasses import dataclass
from pathlib import Path

from . import env

logger = logging.getLogger(__name__)

TRACK_EXTENSIONS = frozenset({".m4a", ".mp3", ".wav", ".ogg", ".flac", ".aac"})
RESERVED_IDS = frozenset({"auto"})
_SLUG = re.compile(r"[^a-z0-9_-]+")
_MAX_ID_LENGTH = 96
_MAX_LABEL_LENGTH = 60


class MusicLibraryError(ValueError):
    """A track the library refuses (bad extension, too large): shown to the user as a 422."""


@dataclass(frozen=True)
class Track:
    id: str
    label: str
    path: Path
    size_bytes: int

    def to_json(self) -> dict[str, object]:
        return {"id": self.id, "label": self.label}


def _slug(stem: str) -> str:
    return _SLUG.sub("-", stem.strip().lower()).strip("-_")[:_MAX_ID_LENGTH]


def _label(stem: str) -> str:
    return re.sub(r"\s+", " ", stem.replace("_", " ")).strip()[:_MAX_LABEL_LENGTH] or "Untitled track"


def _candidate_files() -> list[Path]:
    root = env.music_dir()
    files: list[Path] = []
    for folder in (root, root / "uploads"):
        try:
            entries = sorted(folder.iterdir(), key=lambda path: path.name.lower())
        except OSError:
            continue
        for entry in entries:
            if entry.name.startswith(".") or not entry.is_file() or entry.suffix.lower() not in TRACK_EXTENSIONS:
                continue
            files.append(entry)
    return files


def scan() -> list[Track]:
    """Every usable track, in a stable order. Never raises: a broken folder is simply empty."""
    limit = int(env.max_track_mb() * 1024 * 1024)
    tracks: list[Track] = []
    seen: set[str] = set()
    for path in _candidate_files():
        try:
            size = path.stat().st_size
        except OSError:
            continue
        if size <= 0 or size > limit:
            logger.info("auto_edit_track_skipped name=%s reason=%s", path.name, "size")
            continue
        track_id = _slug(path.stem)
        if not track_id or track_id in RESERVED_IDS or track_id in seen:
            continue
        seen.add(track_id)
        tracks.append(Track(id=track_id, label=_label(path.stem), path=path, size_bytes=size))
    return tracks


def find(track_id: str) -> Track | None:
    return next((track for track in scan() if track.id == track_id), None)


def save_upload(filename: str, data: bytes) -> Track:
    """Store an uploaded track in the library's ``uploads`` folder under a fresh id."""
    if len(data) > env.max_track_mb() * 1024 * 1024:
        raise MusicLibraryError(f"Music files are limited to {env.max_track_mb():g} MB.")
    suffix = Path(filename or "").suffix.lower()
    if suffix not in TRACK_EXTENSIONS:
        allowed = ", ".join(sorted(ext.lstrip(".") for ext in TRACK_EXTENSIONS))
        raise MusicLibraryError(f"Use an audio file ({allowed}).")
    if not data:
        raise MusicLibraryError("The uploaded file is empty.")
    folder = env.music_dir() / "uploads"
    try:
        folder.mkdir(parents=True, exist_ok=True)
        track_id = uuid.uuid4().hex
        path = folder / f"{track_id}{suffix}"
        path.write_bytes(data)
    except OSError as exc:
        logger.warning("auto_edit_upload_failed: %s", exc)
        raise MusicLibraryError("The music file could not be saved.") from None
    return Track(id=track_id, label=_label(Path(filename).stem), path=path, size_bytes=len(data))
