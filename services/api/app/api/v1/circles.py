from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter
from sqlalchemy import func, select

from calendar_core.models import Circle, Event, Idea

from ...deps import CurrentUser, SessionDep
from ...schemas import CircleIn, CircleOut, CircleUpdate
from ...services import circles as service

router = APIRouter(prefix="/circles", tags=["circles"])


async def _out(session, circle: Circle) -> CircleOut:
    event_count = (
        await session.scalar(
            select(func.count(Event.id)).where(Event.circle_id == circle.id)
        )
    ) or 0
    idea_count = (
        await session.scalar(
            select(func.count(Idea.id)).where(Idea.circle_id == circle.id)
        )
    ) or 0
    return CircleOut(
        id=circle.id,
        name=circle.name,
        emoji=circle.emoji,
        color=circle.color,
        position=circle.position,
        eventCount=event_count,
        ideaCount=idea_count,
    )


@router.get("", response_model=list[CircleOut])
async def list_circles(user: CurrentUser, session: SessionDep) -> list[CircleOut]:
    return [
        await _out(session, circle)
        for circle in await service.list_circles(session, user)
    ]


@router.post("", response_model=CircleOut, status_code=201)
async def create_circle(
    payload: CircleIn, user: CurrentUser, session: SessionDep
) -> CircleOut:
    return await _out(session, await service.create_circle(session, user, payload))


@router.patch("/{circle_id}", response_model=CircleOut)
async def update_circle(
    circle_id: UUID, payload: CircleUpdate, user: CurrentUser, session: SessionDep
) -> CircleOut:
    circle = await service.update_circle(session, user, circle_id, payload)
    return await _out(session, circle)


@router.delete("/{circle_id}")
async def delete_circle(
    circle_id: UUID, user: CurrentUser, session: SessionDep
) -> dict:
    await service.delete_circle(session, user, circle_id)
    return {"ok": True}
