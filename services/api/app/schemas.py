from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, Field, field_validator

Privacy = Literal["private", "link", "circle"]
RSVPStatus = Literal["going", "maybe", "declined"]
EventStatus = Literal["planned", "done", "cancelled"]
Theme = Literal["light", "dark", "system"]


def _strip(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    return value or None


class TelegramAuthIn(BaseModel):
    initData: str = Field(min_length=1, max_length=8192)


class ConfigOut(BaseModel):
    dev: bool
    botUsername: str | None = None
    appShortName: str | None = None
    publicUrl: str
    keycloakEnabled: bool = False
    environment: str = "dev"


class UserBrief(BaseModel):
    id: UUID
    firstName: str | None = None
    lastName: str | None = None
    username: str | None = None
    photoUrl: str | None = None


class MeOut(BaseModel):
    user: UserBrief
    timezone: str
    theme: str
    remindersEnabled: bool
    email: str | None = None


class ProfileUpdate(BaseModel):
    firstName: str | None = Field(default=None, max_length=128)
    lastName: str | None = Field(default=None, max_length=128)
    timezone: str | None = Field(default=None, max_length=64)
    theme: Theme | None = None
    remindersEnabled: bool | None = None

    @field_validator("firstName", "lastName")
    @classmethod
    def _clean_name(cls, value: str | None) -> str | None:
        return _strip(value)

    @field_validator("timezone")
    @classmethod
    def _valid_timezone(cls, value: str | None) -> str | None:
        if value is None:
            return None
        try:
            ZoneInfo(value)
        except (ZoneInfoNotFoundError, ValueError) as error:
            raise ValueError("Неизвестный часовой пояс") from error
        return value


class CircleIn(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    emoji: str = Field(default="👥", max_length=16)
    color: str = Field(default="#6251d6", pattern=r"^#[0-9a-fA-F]{6}$")

    @field_validator("name")
    @classmethod
    def _strip_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Название круга не может быть пустым")
        return value

    @field_validator("emoji")
    @classmethod
    def _clean_emoji(cls, value: str) -> str:
        return value.strip() or "👥"


class CircleUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=50)
    emoji: str | None = Field(default=None, max_length=16)
    color: str | None = Field(default=None, pattern=r"^#[0-9a-fA-F]{6}$")


class CircleOut(BaseModel):
    id: UUID
    name: str
    emoji: str
    color: str
    position: int
    eventCount: int = 0
    ideaCount: int = 0


class TaskOut(BaseModel):
    id: UUID
    title: str
    done: bool
    position: int


class TaskIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)

    @field_validator("title")
    @classmethod
    def _strip_title(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Задача не может быть пустой")
        return value


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    done: bool | None = None
    position: int | None = Field(default=None, ge=0, le=10_000)


class PollOptionOut(BaseModel):
    id: UUID
    startsAt: datetime
    voteCount: int
    mine: bool
    voters: list[UserBrief]
    isFinal: bool = False


class PollOut(BaseModel):
    options: list[PollOptionOut]
    totalVotes: int


class PollVoteIn(BaseModel):
    optionIds: list[UUID] = Field(default_factory=list, max_length=20)


class PollOptionIn(BaseModel):
    startsAt: datetime

    @field_validator("startsAt")
    @classmethod
    def _ensure_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)


class PollFinalizeIn(BaseModel):
    optionId: UUID


class EventCreate(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    startsAt: datetime | None = None
    endsAt: datetime | None = None
    description: str | None = Field(default=None, max_length=4000)
    emoji: str = Field(default="✨", max_length=16)
    locationText: str | None = Field(default=None, max_length=200)
    locationUrl: str | None = Field(default=None, max_length=500)
    cover: str = Field(default="preset:sunset", max_length=500)
    privacy: Privacy = "link"
    circleId: UUID | None = None
    pollOptions: list[datetime] = Field(default_factory=list, max_length=20)

    @field_validator("title")
    @classmethod
    def _strip_title(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Название не может быть пустым")
        return value

    @field_validator("emoji")
    @classmethod
    def _clean_emoji(cls, value: str) -> str:
        return value.strip() or "✨"

    @field_validator("locationText", "locationUrl", "description")
    @classmethod
    def _clean_text(cls, value: str | None) -> str | None:
        return _strip(value)

    @field_validator("startsAt", "endsAt")
    @classmethod
    def _ensure_timezone(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)

    @field_validator("pollOptions")
    @classmethod
    def _clean_poll(cls, value: list[datetime]) -> list[datetime]:
        cleaned = []
        for item in value:
            local = item if item.tzinfo else item.replace(tzinfo=UTC)
            cleaned.append(local.astimezone(UTC))
        return list(dict.fromkeys(cleaned))


class EventUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=120)
    startsAt: datetime | None = None
    endsAt: datetime | None = None
    description: str | None = Field(default=None, max_length=4000)
    emoji: str | None = Field(default=None, max_length=16)
    locationText: str | None = Field(default=None, max_length=200)
    locationUrl: str | None = Field(default=None, max_length=500)
    cover: str | None = Field(default=None, max_length=500)
    privacy: Privacy | None = None
    circleId: UUID | None = None
    status: EventStatus | None = None

    @field_validator("startsAt", "endsAt")
    @classmethod
    def _ensure_timezone(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)


class RSVPIn(BaseModel):
    status: RSVPStatus


class CommentIn(BaseModel):
    text: str = Field(min_length=1, max_length=1000)

    @field_validator("text")
    @classmethod
    def _strip_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Комментарий не может быть пустым")
        return value


class ParticipantOut(BaseModel):
    user: UserBrief
    status: str
    role: str


class EventOut(BaseModel):
    id: UUID
    title: str
    description: str | None
    emoji: str
    startsAt: datetime | None
    endsAt: datetime | None
    locationText: str | None
    locationUrl: str | None
    cover: str
    privacy: str
    status: str
    circle: CircleOut | None
    owner: UserBrief
    participants: list[ParticipantOut]
    myStatus: str | None
    myRole: str | None
    isOwner: bool
    shareUrl: str
    commentCount: int
    tasks: list[TaskOut]
    poll: PollOut | None
    createdAt: datetime


class EventsOut(BaseModel):
    events: list[EventOut]


class CommentOut(BaseModel):
    id: UUID
    text: str
    createdAt: datetime
    user: UserBrief
    isMine: bool = False


class CommentsOut(BaseModel):
    comments: list[CommentOut]


class IdeaCreate(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    note: str | None = Field(default=None, max_length=300)
    emoji: str = Field(default="✨", max_length=16)
    circleId: UUID | None = None

    @field_validator("title")
    @classmethod
    def _strip_title(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Идея не может быть пустой")
        return value

    @field_validator("note")
    @classmethod
    def _clean_note(cls, value: str | None) -> str | None:
        return _strip(value)

    @field_validator("emoji")
    @classmethod
    def _clean_emoji(cls, value: str) -> str:
        return value.strip() or "✨"


class IdeaUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=120)
    note: str | None = Field(default=None, max_length=300)
    emoji: str | None = Field(default=None, max_length=16)
    circleId: UUID | None = None


class IdeaOut(BaseModel):
    id: UUID
    title: str
    note: str | None
    emoji: str
    circle: CircleOut | None
    likeCount: int
    likedByMe: bool
    isOwner: bool
    createdAt: datetime


class IdeasOut(BaseModel):
    ideas: list[IdeaOut]


class InboxItem(BaseModel):
    id: str
    type: Literal["invite", "comment", "poll"]
    eventId: UUID
    eventTitle: str
    eventEmoji: str
    actor: UserBrief | None = None
    text: str
    createdAt: datetime
    startsAt: datetime | None = None
    status: str | None = None


class InboxOut(BaseModel):
    items: list[InboxItem]
    pendingCount: int


class CoverUploadOut(BaseModel):
    url: str
