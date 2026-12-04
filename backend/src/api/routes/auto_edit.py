"""Auto Edit (beta) routes: whether the deployment offers it, the local music library, and track uploads.

Every route answers ``enabled: false`` (or 404 for uploads) unless ``AUTO_EDIT_BETA`` is on, so the frontend never
shows the panel on a deployment that does not run the pipeline. Paths never leave this process: tracks are listed
by id and label only.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from ...auth_headers import resolve_authenticated_user_id
from ...config import get_config
from ...database import get_db
from ...utils.async_helpers import run_in_thread
from ...auto_edit import env, library

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auto-edit", tags=["auto-edit"])

# The library scan stats files, so the list is revalidated rather than cached.
LIBRARY_CACHE = "private, no-cache"


async def _authenticate(request: Request, db: AsyncSession) -> str:
    return await resolve_authenticated_user_id(request, db, get_config())


def _tracks() -> list[dict[str, object]]:
    return [track.to_json() for track in library.scan()]


@router.get("")
async def get_auto_edit(
    request: Request, db: AsyncSession = Depends(get_db, scope="function")
):
    """The beta switch plus this machine's usable tracks."""
    await _authenticate(request, db)
    if not env.auto_edit_beta():
        return JSONResponse({"enabled": False, "tracks": []}, headers={"Cache-Control": LIBRARY_CACHE})
    tracks = await run_in_thread(_tracks)
    return JSONResponse({"enabled": True, "tracks": tracks}, headers={"Cache-Control": LIBRARY_CACHE})


@router.get("/tracks")
async def list_tracks(
    request: Request, db: AsyncSession = Depends(get_db, scope="function")
):
    await _authenticate(request, db)
    if not env.auto_edit_beta():
        raise HTTPException(status_code=404, detail="Auto Edit is not enabled")
    tracks = await run_in_thread(_tracks)
    return JSONResponse({"tracks": tracks}, headers={"Cache-Control": LIBRARY_CACHE})


@router.post("/tracks")
async def upload_track(
    request: Request,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db, scope="function"),
):
    """Store one user-supplied track in the music library's uploads folder."""
    await _authenticate(request, db)
    if not env.auto_edit_beta():
        raise HTTPException(status_code=404, detail="Auto Edit is not enabled")
    limit = int(env.max_track_mb() * 1024 * 1024)
    data = await file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(status_code=413, detail=f"Music files are limited to {env.max_track_mb():g} MB.")
    try:
        track = await run_in_thread(library.save_upload, file.filename or "", data)
    except library.MusicLibraryError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    logger.info("auto_edit_track_uploaded track=%s bytes=%d", track.id, track.size_bytes)
    return JSONResponse({"track": track.to_json()}, headers={"Cache-Control": LIBRARY_CACHE})
