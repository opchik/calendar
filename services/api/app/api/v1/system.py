from fastapi import APIRouter

from calendar_core.config import get_settings
from ...schemas import ConfigOut

router = APIRouter(tags=["system"])


@router.get("/config", response_model=ConfigOut)
async def get_config() -> ConfigOut:
    settings = get_settings()
    return ConfigOut(
        dev=settings.is_dev_mode,
        publicUrl=settings.app_url,
        keycloakEnabled=settings.keycloak_enabled_effective,
        environment=settings.environment,
    )
