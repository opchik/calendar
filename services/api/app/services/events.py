from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from calendar_core.config import get_settings
from calendar_core.models import (
    Comment,
    DateVote,
    Event,
    EventDateOption,
    EventParticipant,
    Task,
    User,
)

from ..schemas import (
    CircleOut,
    CommentOut,
    EventCreate,
    EventOut,
    EventUpdate,
    InboxItem,
    ParticipantOut,
    PollOptionOut,
    PollOut,
    TaskOut,
    UserBrief,
)

_EVENT_LOADS = (
    selectinload(Event.owner),
    selectinload(Event.circle),
    selectinload(Event.participants).selectinload(EventParticipant.user),
    selectinload(Event.tasks),
    selectinload(Event.date_options)
    .selectinload(EventDateOption.votes)
    .selectinload(DateVote.user),
)


def user_brief(user: User) -> UserBrief:
    return UserBrief(
        id=user.id,
        firstName=user.first_name,
        lastName=user.last_name,
        username=user.username,
        photoUrl=user.photo_url,
    )


def circle_out(circle) -> CircleOut | None:
    if circle is None:
        return None
    return CircleOut(
        id=circle.id,
        name=circle.name,
        emoji=circle.emoji,
        color=circle.color,
        position=circle.position,
    )


def task_out(task: Task) -> TaskOut:
    return TaskOut(
        id=task.id, title=task.title, done=task.done, position=task.position
    )


def comment_out(comment: Comment, user: User) -> CommentOut:
    return CommentOut(
        id=comment.id,
        text=comment.text,
        createdAt=comment.created_at,
        user=user_brief(comment.user),
        isMine=comment.user_id == user.id,
    )


def _poll_out(event: Event, user: User) -> PollOut | None:
    if not event.date_options:
        return None

    options: list[PollOptionOut] = []
    total = 0
    for option in sorted(event.date_options, key=lambda item: item.starts_at):
        voters = [vote.user for vote in option.votes]
        total += len(voters)
        options.append(
            PollOptionOut(
                id=option.id,
                startsAt=option.starts_at,
                voteCount=len(voters),
                mine=any(vote.user_id == user.id for vote in option.votes),
                voters=[user_brief(voter) for voter in voters],
                isFinal=event.starts_at is not None
                and event.starts_at == option.starts_at,
            )
        )
    return PollOut(options=options, totalVotes=total)


def event_out(event: Event, user: User, comment_count: int) -> EventOut:
    participants = sorted(
        event.participants,
        key=lambda item: (
            0 if item.role == "owner" else 1,
            (item.user.first_name or item.user.username or "").lower(),
        ),
    )
    my_participation = next(
        (item for item in event.participants if item.user_id == user.id), None
    )

    return EventOut(
        id=event.id,
        title=event.title,
        description=event.description,
        emoji=event.emoji,
        startsAt=event.starts_at,
        endsAt=event.ends_at,
        locationText=event.location_text,
        locationUrl=event.location_url,
        cover=event.cover,
        privacy=event.privacy,
        status=event.status,
        circle=circle_out(event.circle),
        owner=user_brief(event.owner),
        participants=[
            ParticipantOut(
                user=user_brief(item.user),
                status=item.status,
                role=item.role,
            )
            for item in participants
        ],
        myStatus=my_participation.status if my_participation else None,
        myRole=my_participation.role if my_participation else None,
        isOwner=event.owner_id == user.id,
        shareUrl=get_settings().share_url(str(event.id)),
        commentCount=comment_count,
        tasks=[task_out(task) for task in event.tasks],
        poll=_poll_out(event, user),
        createdAt=event.created_at,
    )


async def _comment_count(session: AsyncSession, event_id: UUID) -> int:
    return (
        await session.scalar(
            select(func.count(Comment.id)).where(Comment.event_id == event_id)
        )
    ) or 0


async def _load_event(session: AsyncSession, event_id: UUID) -> Event | None:
    return await session.scalar(
        select(Event)
        .where(Event.id == event_id)
        .options(*_EVENT_LOADS)
        .execution_options(populate_existing=True)
    )


async def list_events(
    session: AsyncSession,
    user: User,
    starts_from: datetime,
    starts_to: datetime,
    circle_ids: list[UUID] | None = None,
) -> list[EventOut]:
    participant_ids = select(EventParticipant.event_id).where(
        EventParticipant.user_id == user.id,
        EventParticipant.status.in_(("going", "maybe")),
    )
    comment_count = (
        select(func.count(Comment.id))
        .where(Comment.event_id == Event.id)
        .correlate(Event)
        .scalar_subquery()
    )

    in_range = or_(
        Event.starts_at.is_(None),
        (Event.starts_at >= starts_from) & (Event.starts_at <= starts_to),
    )
    stmt = (
        select(Event, comment_count)
        .where(
            in_range,
            or_(
                Event.owner_id == user.id,
                Event.id.in_(participant_ids),
            ),
        )
        .options(*_EVENT_LOADS)
        .order_by(Event.starts_at.asc().nulls_last(), Event.created_at)
    )

    if circle_ids:
        stmt = stmt.where(
            or_(Event.circle_id.in_(circle_ids), Event.circle_id.is_(None))
        )

    rows = (await session.execute(stmt)).all()
    return [event_out(event, user, count or 0) for event, count in rows]


async def get_accessible_event(
    session: AsyncSession, user: User, event_id: UUID
) -> Event:
    event = await _load_event(session, event_id)
    if event is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Событие не найдено")

    is_participant = any(item.user_id == user.id for item in event.participants)
    if (
        event.owner_id == user.id
        or is_participant
        or event.privacy in {"link", "circle"}
    ):
        return event

    raise HTTPException(status.HTTP_404_NOT_FOUND, "Событие не найдено")


async def get_event_detail(
    session: AsyncSession, user: User, event_id: UUID
) -> EventOut:
    event = await get_accessible_event(session, user, event_id)
    return event_out(event, user, await _comment_count(session, event.id))


async def _validate_circle(
    session: AsyncSession, user: User, circle_id: UUID | None
) -> None:
    if circle_id is None:
        return
    from .circles import get_owned_circle

    await get_owned_circle(session, user, circle_id)


def _validate_times(
    starts_at: datetime | None, ends_at: datetime | None
) -> None:
    if starts_at and ends_at and ends_at <= starts_at:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Окончание должно быть позже начала",
        )


async def create_event(
    session: AsyncSession, user: User, payload: EventCreate, cover: str | None = None
) -> EventOut:
    await _validate_circle(session, user, payload.circleId)

    if payload.privacy == "circle" and payload.circleId is None:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Для приватности «Для круга» выберите круг",
        )

    poll_options = payload.pollOptions
    if payload.startsAt is None and len(poll_options) < 2:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Укажите дату или предложите минимум два варианта для голосования",
        )
    _validate_times(payload.startsAt, payload.endsAt)

    location_text = payload.locationText
    location_url = payload.locationUrl
    if (
        not location_url
        and location_text
        and location_text.startswith(("http://", "https://"))
    ):
        location_url = location_text
        location_text = None

    event = Event(
        owner_id=user.id,
        circle_id=payload.circleId,
        title=payload.title,
        description=payload.description,
        emoji=payload.emoji,
        starts_at=payload.startsAt,
        ends_at=payload.endsAt,
        location_text=location_text,
        location_url=location_url,
        cover=cover or payload.cover,
        privacy=payload.privacy,
    )
    event.participants.append(
        EventParticipant(user_id=user.id, status="going", role="owner")
    )
    for starts_at in poll_options:
        event.date_options.append(EventDateOption(starts_at=starts_at))
    session.add(event)
    await session.commit()

    loaded = await _load_event(session, event.id)
    return event_out(loaded, user, 0)


async def update_event(
    session: AsyncSession, user: User, event_id: UUID, payload: EventUpdate
) -> EventOut:
    event = await get_accessible_event(session, user, event_id)
    if event.owner_id != user.id:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "Менять событие может только автор"
        )

    data = payload.model_dump(exclude_unset=True)
    if "circleId" in data:
        await _validate_circle(session, user, data["circleId"])
        event.circle_id = data["circleId"]

    if "startsAt" in data:
        event.starts_at = data["startsAt"]
    if "endsAt" in data:
        event.ends_at = data["endsAt"]
    _validate_times(event.starts_at, event.ends_at)

    if event.starts_at is None and len(event.date_options) < 2:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "У события без даты должно быть минимум два варианта голосования",
        )

    for field, column in (
        ("title", "title"),
        ("description", "description"),
        ("emoji", "emoji"),
        ("locationText", "location_text"),
        ("locationUrl", "location_url"),
        ("cover", "cover"),
        ("privacy", "privacy"),
        ("status", "status"),
    ):
        if field in data:
            value = data[field]
            if field == "title" and value is not None:
                value = value.strip()
            if field == "emoji" and value is not None:
                value = value.strip() or "✨"
            setattr(event, column, value)

    if event.privacy == "circle" and event.circle_id is None:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Для приватности «Для круга» выберите круг",
        )

    await session.commit()
    loaded = await _load_event(session, event.id)
    return event_out(loaded, user, await _comment_count(session, event.id))


async def delete_event(session: AsyncSession, user: User, event_id: UUID) -> None:
    event = await get_accessible_event(session, user, event_id)
    if event.owner_id != user.id:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "Удалять событие может только автор"
        )

    await session.delete(event)
    await session.commit()


async def rsvp(
    session: AsyncSession, user: User, event_id: UUID, new_status: str
) -> EventOut:
    event = await get_accessible_event(session, user, event_id)
    participation = next(
        (item for item in event.participants if item.user_id == user.id), None
    )

    if participation is None:
        participation = EventParticipant(
            event_id=event.id,
            user_id=user.id,
            status=new_status,
            role="guest",
        )
        session.add(participation)
    elif participation.role != "owner":
        participation.status = new_status

    await session.commit()
    loaded = await _load_event(session, event.id)
    return event_out(loaded, user, await _comment_count(session, event.id))


async def list_comments(
    session: AsyncSession, user: User, event_id: UUID
) -> list[CommentOut]:
    event = await get_accessible_event(session, user, event_id)
    comments = await session.scalars(
        select(Comment)
        .where(Comment.event_id == event.id)
        .options(selectinload(Comment.user))
        .order_by(Comment.created_at)
    )
    return [comment_out(comment, user) for comment in comments]


async def add_comment(
    session: AsyncSession, user: User, event_id: UUID, text: str
) -> CommentOut:
    event = await get_accessible_event(session, user, event_id)
    comment = Comment(event_id=event.id, user_id=user.id, text=text)
    session.add(comment)
    await session.commit()

    loaded = await session.scalar(
        select(Comment)
        .where(Comment.id == comment.id)
        .options(selectinload(Comment.user))
    )
    return comment_out(loaded, user)


async def delete_comment(
    session: AsyncSession, user: User, event_id: UUID, comment_id: UUID
) -> None:
    event = await get_accessible_event(session, user, event_id)
    comment = await session.scalar(
        select(Comment).where(
            Comment.id == comment_id, Comment.event_id == event.id
        )
    )
    if comment is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Комментарий не найден")
    if comment.user_id != user.id and event.owner_id != user.id:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "Удалить может автор комментария"
        )
    await session.delete(comment)
    await session.commit()


async def add_task(
    session: AsyncSession, user: User, event_id: UUID, title: str
) -> EventOut:
    event = await get_accessible_event(session, user, event_id)
    position = len(event.tasks)
    session.add(Task(event_id=event.id, title=title, position=position))
    await session.commit()
    loaded = await _load_event(session, event.id)
    return event_out(loaded, user, await _comment_count(session, event.id))


async def update_task(
    session: AsyncSession,
    user: User,
    event_id: UUID,
    task_id: UUID,
    *,
    title: str | None = None,
    done: bool | None = None,
    position: int | None = None,
) -> EventOut:
    event = await get_accessible_event(session, user, event_id)
    task = await session.scalar(
        select(Task).where(Task.id == task_id, Task.event_id == event.id)
    )
    if task is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Задача не найдена")
    if title is not None:
        task.title = title.strip()
    if done is not None:
        task.done = done
    if position is not None:
        task.position = position
    await session.commit()
    loaded = await _load_event(session, event.id)
    return event_out(loaded, user, await _comment_count(session, event.id))


async def delete_task(
    session: AsyncSession, user: User, event_id: UUID, task_id: UUID
) -> EventOut:
    event = await get_accessible_event(session, user, event_id)
    task = await session.scalar(
        select(Task).where(Task.id == task_id, Task.event_id == event.id)
    )
    if task is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Задача не найдена")
    await session.delete(task)
    await session.commit()
    loaded = await _load_event(session, event.id)
    return event_out(loaded, user, await _comment_count(session, event.id))


async def add_poll_option(
    session: AsyncSession, user: User, event_id: UUID, starts_at: datetime
) -> EventOut:
    event = await get_accessible_event(session, user, event_id)
    if event.owner_id != user.id:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "Добавлять даты может только автор"
        )
    if event.starts_at is not None:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "Дата уже утверждена"
        )
    exists = await session.scalar(
        select(EventDateOption.id).where(
            EventDateOption.event_id == event.id,
            EventDateOption.starts_at == starts_at,
        )
    )
    if exists is None:
        session.add(EventDateOption(event_id=event.id, starts_at=starts_at))
        await session.commit()
    loaded = await _load_event(session, event.id)
    return event_out(loaded, user, await _comment_count(session, event.id))


async def vote_poll(
    session: AsyncSession,
    user: User,
    event_id: UUID,
    option_ids: list[UUID],
) -> EventOut:
    event = await get_accessible_event(session, user, event_id)
    valid = {option.id for option in event.date_options}
    selected = [option_id for option_id in option_ids if option_id in valid]

    await session.execute(
        delete(DateVote).where(
            DateVote.user_id == user.id,
            DateVote.option_id.in_(select(EventDateOption.id).where(
                EventDateOption.event_id == event.id
            )),
        )
    )
    for option_id in selected:
        session.add(DateVote(option_id=option_id, user_id=user.id))
    await session.commit()

    loaded = await _load_event(session, event.id)
    return event_out(loaded, user, await _comment_count(session, event.id))


async def finalize_poll(
    session: AsyncSession, user: User, event_id: UUID, option_id: UUID
) -> EventOut:
    event = await get_accessible_event(session, user, event_id)
    if event.owner_id != user.id:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "Утвердить дату может только автор"
        )
    option = await session.scalar(
        select(EventDateOption).where(
            EventDateOption.id == option_id,
            EventDateOption.event_id == event.id,
        )
    )
    if option is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Вариант даты не найден")

    event.starts_at = option.starts_at
    event.status = "planned"
    await session.commit()
    loaded = await _load_event(session, event.id)
    return event_out(loaded, user, await _comment_count(session, event.id))


async def list_inbox(
    session: AsyncSession, user: User, limit: int = 40
) -> list[InboxItem]:
    """Invitations, polls and fresh comments that involve the current user."""
    now = datetime.now(UTC)
    items: list[InboxItem] = []

    participant_ids = select(EventParticipant.event_id).where(
        EventParticipant.user_id == user.id
    )
    events = (
        await session.scalars(
            select(Event)
            .where(
                Event.owner_id != user.id,
                Event.privacy != "private",
                or_(Event.starts_at.is_(None), Event.starts_at >= now - timedelta(days=7)),
                or_(Event.id.in_(participant_ids), Event.privacy.in_(("link", "circle"))),
            )
            .options(
                selectinload(Event.owner),
                selectinload(Event.participants),
                selectinload(Event.date_options),
            )
            .order_by(Event.created_at.desc())
            .limit(limit)
        )
    ).all()

    for event in events:
        participation = next(
            (item for item in event.participants if item.user_id == user.id), None
        )
        if event.date_options and event.starts_at is None:
            items.append(
                InboxItem(
                    id=f"poll:{event.id}",
                    type="poll",
                    eventId=event.id,
                    eventTitle=event.title,
                    eventEmoji=event.emoji,
                    actor=user_brief(event.owner),
                    text="Предложены даты — выберите удобные",
                    createdAt=event.created_at,
                    startsAt=event.starts_at,
                    status=participation.status if participation else "pending",
                )
            )
            continue
        items.append(
            InboxItem(
                id=f"invite:{event.id}",
                type="invite",
                eventId=event.id,
                eventTitle=event.title,
                eventEmoji=event.emoji,
                actor=user_brief(event.owner),
                text="приглашает вас",
                createdAt=event.created_at,
                startsAt=event.starts_at,
                status=participation.status if participation else "pending",
            )
        )

    comments = (
        await session.execute(
            select(Comment, Event)
            .join(Event, Event.id == Comment.event_id)
            .where(
                Comment.user_id != user.id,
                or_(
                    Event.owner_id == user.id,
                    Event.id.in_(participant_ids),
                ),
            )
            .options(selectinload(Comment.user))
            .order_by(Comment.created_at.desc())
            .limit(20)
        )
    ).all()

    for comment, event in comments:
        items.append(
            InboxItem(
                id=f"comment:{comment.id}",
                type="comment",
                eventId=event.id,
                eventTitle=event.title,
                eventEmoji=event.emoji,
                actor=user_brief(comment.user),
                text=comment.text,
                createdAt=comment.created_at,
                status=None,
            )
        )

    items.sort(key=lambda item: item.createdAt, reverse=True)
    return items[:limit]
