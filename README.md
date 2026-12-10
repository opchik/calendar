# krug — социальный календарь

Веб-приложение для совместных планов. События, круги, идеи, голосования
за дату, задачи, комментарии и RSVP — в одном пространстве. Вход через
Keycloak (OIDC) или dev-режим без авторизации.

Реализация соответствует макету [`docs/plans-2.0.html`](docs/plans-2.0.html).

---

## Возможности

- **Главная** — ближайшие планы, приглашения, идеи и быстрые действия.
- **Календарь** — месяц и список, фильтр по кругам.
- **Круги** — «Семья», «Друзья», «Работа» и свои, с emoji и цветом.
- **Идеи** — то, что пока без даты; лайки и «Запланировать».
- **Входящие** — приглашения и быстрый ответ «Иду / Не знаю / Не смогу».
- **Событие** — описание, место/ссылка, участники, комментарии, чек-лист,
  голосование за дату, смена статуса и приватность.
- **Настройки** — имя, часовой пояс, тёмная тема, напоминания, выход.

---

## Архитектура

```
Браузер
        │ HTTPS
        ▼
   Host nginx  (infra/nginx, TLS)
        │ 127.0.0.1:8080
        ▼
   web (nginx + статика SvelteKit)
        ├── /                → собранный SPA
        ├── /api/            → api:8000
        ├── /uploads/        → api:8000 (том с файлами)
        └── /keycloak/       → keycloak:8080
                                  │
                                  ▼
                            api (FastAPI)
                                  │
                                  ▼
                             db (PostgreSQL)

keycloak ── keycloak-db (PostgreSQL)
```

Сервисы разделены по зоне ответственности и общаются через HTTP и общую БД:

| Сервис | Каталог | Роль |
|---|---|---|
| `calendar_core` | `packages/calendar_core` | настройки, async engine, ORM-модели |
| `api` | `services/api` | REST API, OIDC callback, загрузка файлов, миграции |
| `web` | `services/web` | SvelteKit SPA + nginx-прокси |
| `keycloak` | `infra/keycloak` | OIDC-провайдер, импорт realm |

---

## Структура репозитория

```
packages/calendar_core/
  calendar_core/config.py      настройки из env
  calendar_core/db.py          async engine + session factory
  calendar_core/models.py      SQLAlchemy-модели (источник истины)
services/api/
  app/main.py                  FastAPI, middleware, /healthz, /readyz
  app/middleware.py            лимиты тела, rate limit, CSRF, заголовки
  app/api/v1/                  auth, keycloak, users, circles, events,
                               ideas, inbox, uploads, system
  app/services/                бизнес-логика
  alembic/                     миграции
services/web/
  src/routes/+page.svelte      shell: навигация, модалки, поиск
  src/lib/components/          страницы и формы
  src/lib/stores/app.js        состояние и загрузка данных
  src/lib/api.js               REST-клиент (+ CSRF-заголовок)
  public/                      логотип, favicon, Apple touch icon, manifest
  nginx.conf                   проксирование внутри compose
infra/keycloak/realm-krug.json
infra/nginx/                   host-конфиги TLS
scripts/deploy.sh              доставка стека на сервер
```

---

## Быстрый старт (Docker Compose)

Нужны Docker и Docker Compose v2.

```bash
cp .env.example .env
# отредактируйте .env: пароли и PUBLIC_URL
docker compose up -d --build
docker compose ps
```

Приложение: <http://localhost:8080>. Keycloak: <http://localhost:8080/keycloak>.
Realm `krug` импортируется автоматически при первом запуске.

Если стенд развёрнут до переименования (`plans` / `plans-web`), импорт нового
realm не сработает: создайте `krug` и клиент `krug-web` в админке Keycloak или
пересоздайте стенд через `docker compose down -v` (удалит данные).

Первый вход:

1. Откройте приложение.
2. «Войти через email» → Keycloak.
3. Зарегистрируйте пользователя (в realm включена регистрация) или создайте его
   в админке `http://localhost:8080/keycloak/admin` (`KEYCLOAK_ADMIN_USER` /
   `KEYCLOAK_ADMIN_PASSWORD` из `.env`).

API мигрирует БД сам при старте (`alembic upgrade head` в команде контейнера).
Логи: `docker compose logs -f --tail=100`.

### Демо-вход без Keycloak

Для локальной разработки можно отключить OIDC:

```dotenv
KEYCLOAK_ENABLED=false
DEV_BYPASS_AUTH=true
PUBLIC_URL=http://localhost:8080
```

Dev-вход работает только при не-HTTPS `PUBLIC_URL` — в проде он невозможен.

---

## Keycloak

Realm-файл: `infra/keycloak/realm-krug.json`.

- Realm: `krug`
- Клиент: `krug-web`, public + PKCE (S256), Authorization Code Flow
- Redirect URI:
  - `http://localhost:8080/api/v1/auth/keycloak/callback`
  - `https://calendar.example.com/api/v1/auth/keycloak/callback`

### Свой домен

1. В `realm-krug.json` замените `calendar.example.com` в `redirectUris`,
   `webOrigins`, `rootUrl`, `baseUrl` и `post.logout.redirect.uris`.
2. В `.env` задайте `PUBLIC_URL=https://ваш-домен`.
3. Пересоздайте realm (импорт выполняется только при первом старте):
   ```bash
   docker compose down -v        # удалит и данные БД, только для нового стенда
   docker compose up -d --build
   ```
   На работающем стенде измените Redirect URI в админке Keycloak вручную.

`KC_HOSTNAME` берётся из `PUBLIC_URL`, `KC_HTTP_RELATIVE_PATH=/keycloak`,
поэтому issuer имеет вид `https://домен/keycloak/realms/krug`.

### Почему API ходит в Keycloak по внутреннему адресу

Браузеру нужен публичный `authorization_endpoint` (редирект), а контейнеру API —
`token_endpoint` и `jwks_uri` по адресу `http://keycloak:8080/...`, чтобы не
зависеть от внешнего DNS и TLS. Эти переопределения заданы в
`docker-compose.yml`; issuer при этом остаётся публичным, и `id_token`
проверяется корректно.

---

## Локальная разработка без Docker

Нужны Python 3.12+, Node.js 22.12+ и PostgreSQL 16 (или `docker compose up -d db`).

```bash
make install          # venv, python-зависимости, npm ci
cp .env.example .env
make migrate          # схема БД
make api              # http://localhost:8000
make web              # http://localhost:5173, /api проксируется на :8000
```

Для локального API без Keycloak:

```dotenv
DATABASE_URL=postgresql+asyncpg://calendar:calendar@localhost:5433/calendar
KEYCLOAK_ENABLED=false
DEV_BYPASS_AUTH=true
PUBLIC_URL=http://localhost:8000
```

`make check` собирает фронтенд, компилирует Python и валидирует compose.

---

## Конфигурация

Все переменные читаются `packages/calendar_core/calendar_core/config.py`.
Основные:

| Переменная | По умолчанию | Назначение |
|---|---|---|
| `ENVIRONMENT` | `dev` | `prod` отключает `/api/docs` |
| `PUBLIC_URL` | `http://localhost:8080` | внешний адрес, issuer, cookies |
| `DATABASE_URL` | localhost | подключение API |
| `KEYCLOAK_ENABLED` | `false` | включить OIDC-вход |
| `KEYCLOAK_ISSUER` | пусто | публичный issuer |
| `KEYCLOAK_CLIENT_ID` | пусто | `krug-web` |
| `DEV_BYPASS_AUTH` | `false` | вход без авторизации только для HTTP |
| `SESSION_TTL_SEC` | 30 дней | срок cookie-сессии |
| `RATE_LIMIT_RPM` | 180 | чтение, запросов/мин на IP |
| `RATE_LIMIT_AUTH_RPM` | 12 | авторизация |
| `RATE_LIMIT_WRITE_RPM` | 90 | изменения |
| `MAX_REQUEST_MB` | 12 | лимит тела запроса |
| `CSRF_PROTECTION` | `true` | Origin + `X-Requested-With` |
| `TRUST_PROXY` | `false` | доверять `X-Forwarded-For` (в compose `true`) |
| `MAX_COVER_MB` | 5 | размер обложки |

Полный шаблон — [`.env.example`](.env.example).

---

## База данных и миграции

Модели: `packages/calendar_core/calendar_core/models.py`.
Миграции: `services/api/alembic/versions/`.

```bash
# применить
docker compose run --rm api alembic upgrade head
# новая миграция после изменения моделей
cd services/api && alembic revision --autogenerate -m "change"
```

Ключевые таблицы: `users`, `sessions`, `circles`, `events`,
`event_participants`, `event_date_options`, `date_votes`, `tasks`,
`comments`, `ideas`, `idea_likes`.

---

## Безопасность

Защита реализована в сервисе, а не только на периметре:

- **Тело запроса** — `BodyLimitMiddleware` (12 МБ по умолчанию).
- **Rate limit** — скользящее окно по IP: отдельные лимиты для чтения,
  записи и авторизации.
- **CSRF** — для cookie-сессий мутации требуют `X-Requested-With: calendar`
  и допустимый `Origin`.
- **Сессии** — случайный токен, в БД только SHA-256, HttpOnly + SameSite,
  `Secure` при HTTPS.
- **Keycloak** — PKCE, проверка подписи `id_token` по JWKS, issuer, audience.
- **Заголовки** — `nosniff`, `Referrer-Policy`, `Permissions-Policy`,
  `Cache-Control: no-store` для API.
- **Доступ** — проверка владельца/участника круга и события на каждом запросе.
- **Валидация** — Pydantic-схемы, ограничения длины и допустимые статусы.
- **Загрузки** — белый список типов, случайные имена, лимит размера.

Для нескольких реплик API rate limit нужно вынести в Redis (текущий лимитер
считает в памяти процесса).

---

## Продакшен

Стек слушает `127.0.0.1:${APP_PORT:-8080}` (контейнер `web`, `nginx` работает
от непривилегированного пользователя на порту 8080). TLS и домен обслуживает
**системный nginx** сервера, который проксирует запросы на этот порт
(несколько сайтов на одном nginx — нормально). Домен в коде не прописан: он
задаётся через `PUBLIC_URL` и конфиг системного nginx.

1. Сервер с Docker и Docker Compose v2, домен, DNS A-запись.
2. Разверните каталог и создайте `.env` (не коммитится). Минимально:
   ```dotenv
   ENVIRONMENT=prod                 # скрывает /docs, включает проверки
   PUBLIC_URL=https://<домен>       # обязательно https
   DEV_BYPASS_AUTH=false
   KEYCLOAK_ENABLED=true
   TRUST_PROXY=true
   POSTGRES_PASSWORD=<сильный пароль>
   KEYCLOAK_DB_PASSWORD=<сильный пароль>
   KEYCLOAK_ADMIN_PASSWORD=<сильный пароль>

   # Сброс пароля по e-mail (Keycloak). Без него «Забыли пароль» не отправит письмо.
   KC_SMTP_HOST=smtp.example.com
   KC_SMTP_PORT=587
   KC_SMTP_FROM=noreply@example.com
   KC_SMTP_FROM_DISPLAY_NAME=Круг
   KC_SMTP_AUTH=true
   KC_SMTP_USER=<логин>
   KC_SMTP_PASSWORD=<пароль>
   KC_SMTP_STARTTLS=true            # для 465: STARTTLS=false, SSL=true
   KC_SMTP_SSL=false
   KC_VERIFY_EMAIL=false            # true — требовать подтверждение почты
   ```
   В `prod` сервис не стартует, если `PUBLIC_URL` не `https://…` или включён
   `DEV_BYPASS_AUTH`.
3. Запустите стек:
   ```bash
   docker compose up -d --build
   ```
4. Проксируйте системным nginx на `http://127.0.0.1:8080`. Пример vhost —
   `infra/nginx/calendar.conf` (замените домен и пути к сертификатам; если у
   вас уже настроен мультисайтовый nginx, добавьте только `location /`).
5. Проверка:
   ```bash
   ./scripts/healthcheck.sh https://<домен>
   python3 scripts/smoke_test.py https://<домен>
   docker compose ps
   ```

### Деплой

`scripts/deploy.sh` (параметры — `.deploy.yml`, пример
`.deploy.example.yml`) собирает образы локально, отправляет их по SSH,
**синхронизирует `infra/` и `docker-compose.yml`**, перезапускает compose,
применяет к работающему Keycloak настройки realm (тема, регистрация, SMTP из
`.env`) через `kcadm` и проверяет `/healthz`. `.env` на сервере скрипт не
трогает — держите секреты там.

Realm-импорт (`--import-realm`) выполняется только на пустой БД, поэтому
изменения realm на живом стенде доезжают именно шагом `kcadm` в деплое.

### Бэкапы

```bash
./scripts/backup.sh          # db-*.sql.gz + uploads-*.tar.gz в ./backups
```

Скрипт читает `.env`, делает `pg_dump` и архив тома `uploads-data`, удаляет
файлы старше `BACKUP_RETENTION_DAYS` (по умолчанию 14). Добавьте в cron:
```cron
15 3 * * * cd /opt/calendar && ./scripts/backup.sh >> backups/backup.log 2>&1
```
Восстановление БД:
```bash
gunzip -c backups/db-<stamp>.sql.gz | docker compose exec -T db psql -U calendar calendar
```

### Мониторинг и эксплуатация

- `scripts/healthcheck.sh <url>` проверяет `/healthz`, `/api/v1/config` и OIDC
  discovery; годится для cron/uptime-проверок (ненулевой код при сбое).
- Логи Docker ограничены (json-file, 10 МБ × 3) — диск не разрастётся.
- Для нескольких реплик API in-memory rate limit и `KC_CACHE=local` нужно
  заменить общими (Redis / кластерный кэш).
- Файлы обложек (`/uploads/`) раздаются без авторизации по неугадываемым
  UUID-именам: не кладите туда приватные данные.

---

## API (кратко)

Префикс `/api/v1`, авторизация — cookie `sid`.

| Метод | Путь | Назначение |
|---|---|---|
| `GET` | `/config` | публичная конфигурация |
| `GET` | `/auth/keycloak/login` | редирект в Keycloak |
| `GET` | `/auth/keycloak/callback` | обмен кода, сессия |
| `POST` | `/auth/logout` | выход |
| `GET/PATCH` | `/me` | профиль и настройки |
| `GET/POST` | `/circles` | круги |
| `PATCH/DELETE` | `/circles/{id}` | изменение/удаление |
| `GET/POST` | `/events` | список и создание |
| `GET/PATCH/DELETE` | `/events/{id}` | карточка, изменение, удаление |
| `POST` | `/events/{id}/rsvp` | ответ на приглашение |
| `GET/POST` | `/events/{id}/comments` | комментарии |
| `POST/PATCH/DELETE` | `/events/{id}/tasks...` | чек-лист |
| `POST` | `/events/{id}/poll/options` | вариант даты |
| `POST` | `/events/{id}/poll/vote` | голос |
| `POST` | `/events/{id}/poll/finalize` | выбрать дату |
| `GET/POST` | `/ideas` | идеи |
| `POST` | `/ideas/{id}/like` | лайк |
| `GET` | `/inbox` | входящие |
| `POST` | `/uploads` | обложка |
| `GET` | `/healthz`, `/readyz` | здоровье |

В `dev` документация OpenAPI: `/api/docs`.
