from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from ...deps import CurrentUser, SessionDep
from ...schemas import (
    CommentIn,
    CommentOut,
    CommentsOut,
    EventCreate,
    EventOut,
    EventsOut,
    EventUpdate,
    PollFinalizeIn,
    PollOptionIn,
    PollVoteIn,
    RSVPIn,
    TaskIn,
    TaskUpdate,
)
from ...services import events as service

router = APIRouter(prefix="/events", tags=["events"])


def _as_utc(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


@router.get("", response_model=EventsOut)
async def list_events(
    user: CurrentUser,
    session: SessionDep,
    date_from: Annotated[datetime | None, Query(alias="from")] = None,
    date_to: Annotated[datetime | None, Query(alias="to")] = None,
    circles: Annotated[list[UUID] | None, Query()] = None,
) -> EventsOut:
    now = datetime.now(UTC)
    starts_from = _as_utc(date_from) if date_from else now - timedelta(days=92)
    starts_to = _as_utc(date_to) if date_to else now + timedelta(days=365)

    return EventsOut(
        events=await service.list_events(
            session, user, starts_from, starts_to, circles or None
        )
    )


@router.post("", response_model=EventOut, status_code=201)
async def create_event(
    payload: EventCreate, user: CurrentUser, session: SessionDep
) -> EventOut:
    return await service.create_event(session, user, payload)


@router.get("/{event_id}", response_model=EventOut)
async def get_event(event_id: UUID, user: CurrentUser, session: SessionDep) -> EventOut:
    return await service.get_event_detail(session, user, event_id)


@router.patch("/{event_id}", response_model=EventOut)
async def update_event(
    event_id: UUID,
    payload: EventUpdate,
    user: CurrentUser,
    session: SessionDep,
) -> EventOut:
    return await service.update_event(session, user, event_id, payload)


@router.delete("/{event_id}")
async def delete_event(event_id: UUID, user: CurrentUser, session: SessionDep) -> dict:
    await service.delete_event(session, user, event_id)
    return {"ok": True}


@router.post("/{event_id}/rsvp", response_model=EventOut)
async def rsvp(
    event_id: UUID,
    payload: RSVPIn,
    user: CurrentUser,
    session: SessionDep,
) -> EventOut:
    return await service.rsvp(session, user, event_id, payload.status)


@router.get("/{event_id}/comments", response_model=CommentsOut)
async def list_comments(
    event_id: UUID, user: CurrentUser, session: SessionDep
) -> CommentsOut:
    return CommentsOut(comments=await service.list_comments(session, user, event_id))


@router.post("/{event_id}/comments", response_model=CommentOut, status_code=201)
async def add_comment(
    event_id: UUID,
    payload: CommentIn,
    user: CurrentUser,
    session: SessionDep,
) -> CommentOut:
    return await service.add_comment(session, user, event_id, payload.text)


@router.delete("/{event_id}/comments/{comment_id}")
async def delete_comment(
    event_id: UUID,
    comment_id: UUID,
    user: CurrentUser,
    session: SessionDep,
) -> dict:
    await service.delete_comment(session, user, event_id, comment_id)
    return {"ok": True}


@router.post("/{event_id}/tasks", response_model=EventOut, status_code=201)
async def add_task(
    event_id: UUID,
    payload: TaskIn,
    user: CurrentUser,
    session: SessionDep,
) -> EventOut:
    return await service.add_task(session, user, event_id, payload.title)


@router.patch("/{event_id}/tasks/{task_id}", response_model=EventOut)
async def update_task(
    event_id: UUID,
    task_id: UUID,
    payload: TaskUpdate,
    user: CurrentUser,
    session: SessionDep,
) -> EventOut:
    return await service.update_task(
        session,
        user,
        event_id,
        task_id,
        title=payload.title,
        done=payload.done,
        position=payload.position,
    )


@router.delete("/{event_id}/tasks/{task_id}", response_model=EventOut)
async def delete_task(
    event_id: UUID,
    task_id: UUID,
    user: CurrentUser,
    session: SessionDep,
) -> EventOut:
    return await service.delete_task(session, user, event_id, task_id)


@router.post("/{event_id}/poll/options", response_model=EventOut, status_code=201)
async def add_poll_option(
    event_id: UUID,
    payload: PollOptionIn,
    user: CurrentUser,
    session: SessionDep,
) -> EventOut:
    return await service.add_poll_option(
        session, user, event_id, payload.startsAt
    )


@router.post("/{event_id}/poll/vote", response_model=EventOut)
async def vote_poll(
    event_id: UUID,
    payload: PollVoteIn,
    user: CurrentUser,
    session: SessionDep,
) -> EventOut:
    return await service.vote_poll(session, user, event_id, payload.optionIds)


@router.post("/{event_id}/poll/finalize", response_model=EventOut)
async def finalize_poll(
    event_id: UUID,
    payload: PollFinalizeIn,
    user: CurrentUser,
    session: SessionDep,
) -> EventOut:
    return await service.finalize_poll(session, user, event_id, payload.optionId)
