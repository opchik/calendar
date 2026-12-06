from __future__ import annotations

from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from calendar_core.models import Circle, Idea, IdeaLike, User
from ..schemas import IdeaCreate, IdeaOut, IdeaUpdate
from .events import circle_out


async def _out(session: AsyncSession, idea: Idea, user: User) -> IdeaOut:
    like_count = (
        await session.scalar(
            select(func.count(IdeaLike.user_id)).where(IdeaLike.idea_id == idea.id)
        )
    ) or 0
    liked = await session.scalar(
        select(IdeaLike.user_id).where(
            IdeaLike.idea_id == idea.id, IdeaLike.user_id == user.id
        )
    )
    return IdeaOut(
        id=idea.id,
        title=idea.title,
        note=idea.note,
        emoji=idea.emoji,
        circle=circle_out(idea.circle),
        likeCount=like_count,
        likedByMe=liked is not None,
        isOwner=idea.owner_id == user.id,
        createdAt=idea.created_at,
    )


async def _load(session: AsyncSession, idea_id: UUID) -> Idea | None:
    return await session.scalar(
        select(Idea)
        .where(Idea.id == idea_id)
        .options(selectinload(Idea.circle))
        .execution_options(populate_existing=True)
    )


async def _owned_circle(
    session: AsyncSession, user: User, circle_id: UUID | None
) -> Circle | None:
    if circle_id is None:
        return None
    circle = await session.scalar(
        select(Circle).where(Circle.id == circle_id, Circle.owner_id == user.id)
    )
    if circle is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Круг не найден")
    return circle


async def list_ideas(session: AsyncSession, user: User) -> list[IdeaOut]:
    ideas = (
        await session.scalars(
            select(Idea)
            .where(Idea.owner_id == user.id)
            .options(selectinload(Idea.circle))
            .order_by(Idea.created_at.desc())
        )
    ).all()
    return [await _out(session, idea, user) for idea in ideas]


async def create_idea(
    session: AsyncSession, user: User, payload: IdeaCreate
) -> IdeaOut:
    await _owned_circle(session, user, payload.circleId)
    idea = Idea(
        owner_id=user.id,
        circle_id=payload.circleId,
        title=payload.title,
        note=payload.note,
        emoji=payload.emoji,
    )
    session.add(idea)
    await session.commit()
    loaded = await _load(session, idea.id)
    return await _out(session, loaded, user)


async def update_idea(
    session: AsyncSession, user: User, idea_id: UUID, payload: IdeaUpdate
) -> IdeaOut:
    idea = await _load(session, idea_id)
    if idea is None or idea.owner_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Идея не найдена")

    data = payload.model_dump(exclude_unset=True)
    if "circleId" in data:
        await _owned_circle(session, user, data["circleId"])
        idea.circle_id = data["circleId"]
    for field, column in (("title", "title"), ("note", "note"), ("emoji", "emoji")):
        if field in data:
            value = data[field]
            if field == "emoji" and value is not None:
                value = value.strip() or "✨"
            if field == "title" and value is not None:
                value = value.strip()
            setattr(idea, column, value)

    await session.commit()
    loaded = await _load(session, idea_id)
    return await _out(session, loaded, user)


async def delete_idea(session: AsyncSession, user: User, idea_id: UUID) -> None:
    idea = await _load(session, idea_id)
    if idea is None or idea.owner_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Идея не найдена")
    await session.delete(idea)
    await session.commit()


async def toggle_like(session: AsyncSession, user: User, idea_id: UUID) -> IdeaOut:
    idea = await _load(session, idea_id)
    if idea is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Идея не найдена")

    like = await session.scalar(
        select(IdeaLike).where(
            IdeaLike.idea_id == idea.id, IdeaLike.user_id == user.id
        )
    )
    if like is None:
        session.add(IdeaLike(idea_id=idea.id, user_id=user.id))
    else:
        await session.delete(like)
    await session.commit()
    loaded = await _load(session, idea_id)
    return await _out(session, loaded, user)
