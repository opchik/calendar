from __future__ import annotations

import asyncio
import uuid

from fastapi import APIRouter, HTTPException, UploadFile, status

from calendar_core.config import get_settings

from ...deps import CurrentUser
from ...schemas import CoverUploadOut

router = APIRouter(prefix="/uploads", tags=["uploads"])


def _detect_extension(data: bytes) -> str | None:
    if data.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return ".gif"
    if len(data) > 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    return None


@router.post("/cover", response_model=CoverUploadOut, status_code=201)
async def upload_cover(_: CurrentUser, file: UploadFile) -> CoverUploadOut:
    settings = get_settings()
    data = await file.read(settings.max_cover_bytes + 1)

    if not data:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Файл пустой")
    if len(data) > settings.max_cover_bytes:
        raise HTTPException(
            status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            f"Максимум {settings.max_cover_mb} МБ",
        )

    extension = _detect_extension(data)
    if extension is None:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Поддерживаются только JPG, PNG, WEBP и GIF",
        )

    directory = settings.upload_dir_path
    await asyncio.to_thread(directory.mkdir, parents=True, exist_ok=True)

    filename = f"{uuid.uuid4().hex}{extension}"
    await asyncio.to_thread((directory / filename).write_bytes, data)
    return CoverUploadOut(url=f"/uploads/{filename}")
