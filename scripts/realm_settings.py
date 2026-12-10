#!/usr/bin/env python3
"""Print a partial Keycloak realm representation (JSON) from the local env.

Reads `.env` in the repository root (falling back to process env) and emits the
realm settings that must be kept in sync on a running stack: theme, registration
options and SMTP. Consumed by scripts/deploy.sh, which pipes it into the Keycloak
container and applies it with kcadm.

Keeping it on the local side means SMTP secrets never touch the server disk.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_env(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if path.exists():
        for raw in path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            values[key.strip()] = value
    values.update(os.environ)
    return values


def as_bool(value: str | None, default: bool = False) -> str:
    if value is None or value == "":
        return "true" if default else "false"
    return "true" if value.strip().lower() in {"1", "true", "yes", "on"} else "false"


def main() -> int:
    env = load_env(ROOT / ".env")

    settings: dict[str, object] = {
        "loginTheme": "krug",
        "registrationEmailAsUsername": False,
        "resetPasswordAllowed": True,
        "verifyEmail": as_bool(env.get("KC_VERIFY_EMAIL"), False) == "true",
        "internationalizationEnabled": True,
        "supportedLocales": ["ru", "en"],
        "defaultLocale": "ru",
    }

    host = (env.get("KC_SMTP_HOST") or "").strip()
    if host:
        smtp = {
            "host": host,
            "port": (env.get("KC_SMTP_PORT") or "587").strip(),
            "from": (env.get("KC_SMTP_FROM") or "").strip(),
            "fromDisplayName": (env.get("KC_SMTP_FROM_DISPLAY_NAME") or "").strip(),
            "auth": as_bool(env.get("KC_SMTP_AUTH"), True),
            "starttls": as_bool(env.get("KC_SMTP_STARTTLS"), True),
            "ssl": as_bool(env.get("KC_SMTP_SSL"), False),
        }
        if smtp["auth"] == "true":
            smtp["user"] = (env.get("KC_SMTP_USER") or "").strip()
            smtp["password"] = env.get("KC_SMTP_PASSWORD") or ""
        settings["smtpServer"] = smtp

    json.dump(settings, sys.stdout, ensure_ascii=False)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
