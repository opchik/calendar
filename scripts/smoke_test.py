#!/usr/bin/env python3
"""Smoke-проверка запущенного стека по публичному URL (только stdlib).

Проверяет health, конфиг, доступность Keycloak и что форма регистрации содержит
поле никнейма и не содержит фамилии.

    python3 scripts/smoke_test.py http://localhost:8080
"""
from __future__ import annotations

import re
import sys
import urllib.error
import urllib.request
from http.cookiejar import CookieJar

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080").rstrip("/")


def get(url: str, opener: urllib.request.OpenerDirector) -> tuple[int, str, str]:
    request = urllib.request.Request(url, headers={"Accept-Language": "ru"})
    try:
        with opener.open(request, timeout=15) as response:
            return response.status, response.read().decode("utf-8", "replace"), response.url
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode("utf-8", "replace"), url


def fail(message: str) -> None:
    print(f"FAIL: {message}", file=sys.stderr)
    raise SystemExit(1)


def main() -> None:
    jar = CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))

    status, body, _ = get(f"{BASE}/healthz", opener)
    if status != 200 or '"status":"ok"' not in body:
        fail(f"/healthz -> {status}: {body[:200]}")

    status, body, _ = get(f"{BASE}/api/v1/config", opener)
    if status != 200:
        fail(f"/api/v1/config -> {status}")

    status, body, _ = get(
        f"{BASE}/keycloak/realms/krug/.well-known/openid-configuration", opener
    )
    if status != 200 or "authorization_endpoint" not in body:
        fail(f"Keycloak discovery -> {status}")

    # Start the login flow (follows the redirect to the hosted Keycloak page).
    status, page, _ = get(f"{BASE}/api/v1/auth/keycloak/login", opener)
    if status != 200:
        fail(f"login page -> {status}")

    match = re.search(r'href="([^"]*registration[^"]*)"', page)
    if not match:
        fail("no registration link on login page")

    # Keycloak marks its auth-session cookies Secure, so over plain http a
    # normal client drops them and the registration page fails with 400. The
    # field checks are only meaningful over https (production).
    if not BASE.startswith("https://"):
        print(f"OK: {BASE} (registration field check skipped over http)")
        return

    link = match.group(1).replace("&amp;", "&")
    if link.startswith("/"):
        link = BASE + link
    status, page, _ = get(link, opener)
    if status != 200:
        fail(f"registration page -> {status}")
    if 'name="username"' not in page:
        fail("registration form has no username field")
    if 'name="lastName"' in page:
        fail("registration form still has lastName field")

    print(f"OK: {BASE}")


if __name__ == "__main__":
    main()
