from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter

from ...deps import CurrentUser, SessionDep
from ...schemas import IdeaCreate, IdeaOut, IdeaUpdate, IdeasOut
from ...services import ideas as service

router = APIRouter(prefix="/ideas", tags=["ideas"])


@router.get("", response_model=IdeasOut)
async def list_ideas(user: CurrentUser, session: SessionDep) -> IdeasOut:
    return IdeasOut(ideas=await service.list_ideas(session, user))


@router.post("", response_model=IdeaOut, status_code=201)
async def create_idea(
    payload: IdeaCreate, user: CurrentUser, session: SessionDep
) -> IdeaOut:
    return await service.create_idea(session, user, payload)


@router.patch("/{idea_id}", response_model=IdeaOut)
async def update_idea(
    idea_id: UUID, payload: IdeaUpdate, user: CurrentUser, session: SessionDep
) -> IdeaOut:
    return await service.update_idea(session, user, idea_id, payload)


@router.delete("/{idea_id}")
async def delete_idea(idea_id: UUID, user: CurrentUser, session: SessionDep) -> dict:
    await service.delete_idea(session, user, idea_id)
    return {"ok": True}


@router.post("/{idea_id}/like", response_model=IdeaOut)
async def toggle_like(idea_id: UUID, user: CurrentUser, session: SessionDep) -> IdeaOut:
    return await service.toggle_like(session, user, idea_id)
