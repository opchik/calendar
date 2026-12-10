from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.api.v1.keycloak import _safe_next
from app.api.v1.uploads import _detect_extension
from app.security import hash_token, new_session_token
from calendar_core.config import Settings


def test_hash_token_is_stable_and_distinct() -> None:
    assert hash_token("abc") == hash_token("abc")
    assert hash_token("abc") != hash_token("abd")
    assert len(hash_token("abc")) == 64


def test_session_tokens_are_unique() -> None:
    tokens = {new_session_token() for _ in range(100)}
    assert len(tokens) == 100
    assert all(len(token) >= 32 for token in tokens)


def test_safe_next_allows_local_paths() -> None:
    assert _safe_next("/events/1") == "/events/1"
    assert _safe_next("/") == "/"


@pytest.mark.parametrize(
    "value",
    [None, "", "https://evil.example", "//evil.example", "/\\evil", "/a\nb"],
)
def test_safe_next_rejects_external_or_control(value: str | None) -> None:
    assert _safe_next(value) == "/"


@pytest.mark.parametrize(
    ("data", "extension"),
    [
        (b"\xff\xd8\xff\xe0rest", ".jpg"),
        (b"\x89PNG\r\n\x1a\nrest", ".png"),
        (b"GIF89arest", ".gif"),
        (b"RIFF\0\0\0\0WEBPrest", ".webp"),
        (b"not an image", None),
    ],
)
def test_detect_extension(data: bytes, extension: str | None) -> None:
    assert _detect_extension(data) == extension


def test_prod_requires_https() -> None:
    with pytest.raises(ValidationError):
        Settings(environment="prod", public_url="http://example.com")


def test_prod_forbids_dev_bypass() -> None:
    with pytest.raises(ValidationError):
        Settings(
            environment="prod",
            public_url="https://example.com",
            dev_bypass_auth=True,
        )


def test_prod_valid_config() -> None:
    settings = Settings(environment="prod", public_url="https://example.com/")
    assert settings.public_url == "https://example.com"
    assert settings.is_dev_mode is False
    assert settings.secure_cookies is True


def test_dev_bypass_disabled_for_https() -> None:
    settings = Settings(
        environment="dev",
        public_url="https://example.com",
        dev_bypass_auth=True,
    )
    assert settings.is_dev_mode is False


def test_allowed_origins_include_app_url() -> None:
    settings = Settings(public_url="https://example.com", allowed_origins="https://a.io")
    assert "https://example.com" in settings.allowed_origins_list
    assert "https://a.io" in settings.allowed_origins_list
