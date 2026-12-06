from fastapi import APIRouter

from calendar_core.models import User

from ...deps import CurrentUser, SessionDep
from ...schemas import MeOut, ProfileUpdate
from ...services.events import user_brief

router = APIRouter(tags=["users"])


def _me(user: User) -> MeOut:
    return MeOut(
        user=user_brief(user),
        timezone=user.timezone,
        theme=user.theme,
        remindersEnabled=user.reminders_enabled,
        email=user.email,
    )


@router.get("/me", response_model=MeOut)
async def me(user: CurrentUser) -> MeOut:
    return _me(user)


@router.patch("/me", response_model=MeOut)
async def update_me(
    payload: ProfileUpdate, user: CurrentUser, session: SessionDep
) -> MeOut:
    data = payload.model_dump(exclude_unset=True)
    for field, column in (
        ("firstName", "first_name"),
        ("lastName", "last_name"),
        ("timezone", "timezone"),
        ("theme", "theme"),
        ("remindersEnabled", "reminders_enabled"),
    ):
        if field in data:
            setattr(user, column, data[field])
    await session.commit()
    await session.refresh(user)
    return _me(user)
