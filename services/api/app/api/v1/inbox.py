from __future__ import annotations

from fastapi import APIRouter

from ...deps import CurrentUser, SessionDep
from ...schemas import InboxOut
from ...services.events import list_inbox

router = APIRouter(prefix="/inbox", tags=["inbox"])


@router.get("", response_model=InboxOut)
async def inbox(user: CurrentUser, session: SessionDep) -> InboxOut:
    items = await list_inbox(session, user)
    pending = sum(1 for item in items if item.status == "pending")
    return InboxOut(items=items, pendingCount=pending)
