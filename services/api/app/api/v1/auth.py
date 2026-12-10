from __future__ import annotations

from fastapi import APIRouter, Request, Response
from sqlalchemy import delete

from calendar_core.config import get_settings
from ...deps import SessionDep
from calendar_core.models import Session as UserSession
from ...security import hash_token

router = APIRouter(tags=["auth"])


@router.post("/auth/logout")
async def logout(
    request: Request,
    response: Response,
    session: SessionDep,
) -> dict:
    token = request.cookies.get("sid")
    if token:
        await session.execute(
            delete(UserSession).where(UserSession.token_hash == hash_token(token))
        )
        await session.commit()

    secure = get_settings().public_url.startswith("https://")
    response.delete_cookie(
        "sid",
        path="/",
        secure=secure,
        samesite="lax",
    )
    return {"ok": True}
