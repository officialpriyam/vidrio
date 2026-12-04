"""Auto Edit request contract (beta).

Stored as ``tasks.auto_edit`` (JSONB). ``to_json()`` keeps only what differs from "off", so a task without Auto
Edit stores NULL and reads back as the defaults. Two readers, like ``edit_fx.settings``:

- ``parse_auto_edit`` for API input: strict, so a client bug is a 422 before any charge.
- ``read_auto_edit`` for persisted data: never raises, drops unknown keys, and falls back per key.
"""

from __future__ import annotations

import json
import logging
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from ..edit_fx.compat import known_fields, log_dropped

logger = logging.getLogger(__name__)

AUTO_EDIT_TRACK_UNSET: Literal["auto"] = "auto"


class AutoEditSettings(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    music: bool = False
    # "auto" picks a track deterministically from the task; anything else is a library track id.
    music_track: str = Field(default=AUTO_EDIT_TRACK_UNSET, max_length=96)
    effects: Literal["off", "low", "medium", "high"] = "off"
    when_needed: bool = False
    montage: bool = False
    montage_count: int = Field(default=3, ge=2, le=4)

    def to_json(self) -> dict[str, Any]:
        result: dict[str, Any] = {}
        if self.music:
            result.update(music=True, music_track=self.music_track or AUTO_EDIT_TRACK_UNSET)
        if self.effects != "off":
            result["effects"] = self.effects
        if self.montage:
            result.update(montage=True, montage_count=self.montage_count)
        if result and self.when_needed:
            result["when_needed"] = True
        return result


class AutoEditError(ValueError):
    """An ``auto_edit`` request value the API rejects (422 ``INVALID_AUTO_EDIT``)."""


def parse_auto_edit(raw: object) -> AutoEditSettings:
    """Strict: ``None`` / ``{}`` → off; a non-dict, an unknown key or a bad type/value → ``AutoEditError``."""
    if raw is None:
        return AutoEditSettings()
    if not isinstance(raw, dict):
        raise AutoEditError("auto_edit must be an object")
    if not raw:
        return AutoEditSettings()
    unknown = sorted(str(key) for key in raw if key not in AutoEditSettings.model_fields)
    if unknown:
        raise AutoEditError(f"Unknown auto_edit setting: {', '.join(unknown)}")
    try:
        return AutoEditSettings.model_validate(raw, strict=True)
    except ValidationError as exc:
        problems = sorted({".".join(str(part) for part in error["loc"]) or "auto_edit" for error in exc.errors()})
        raise AutoEditError(f"Invalid auto_edit setting: {', '.join(problems)}") from None


def read_auto_edit(raw: object) -> AutoEditSettings:
    """Lenient: a dict or JSON string (asyncpg may return either), never raises, unknown keys dropped."""
    try:
        if isinstance(raw, (str, bytes, bytearray)):
            try:
                raw = json.loads(raw)
            except (TypeError, ValueError):
                return AutoEditSettings()
        if not isinstance(raw, dict) or not raw:
            return AutoEditSettings()
        clean, dropped = known_fields(AutoEditSettings, raw)
        log_dropped("auto_edit", dropped)
        values: dict[str, Any] = {}
        for key, value in clean.items():
            try:
                AutoEditSettings.model_validate({key: value}, strict=True)
            except ValidationError:
                logger.info("auto_edit_invalid_value key=%s", key)
                continue
            values[key] = value
        return AutoEditSettings.model_validate(values, strict=True)
    except Exception:  # a persisted value must never break a render
        logger.warning("Could not read a stored auto_edit; treating it as off", exc_info=True)
        return AutoEditSettings()
