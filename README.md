# krug — социальный календарь

Telegram Mini App и веб-приложение для совместных планов. События, круги,
идеи, голосования за дату, задачи, комментарии и RSVP — в одном пространстве.
Вход через Telegram `initData` или Keycloak (OIDC), напоминания приходят в
Telegram за 24 и 2 часа.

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
- **Бот** — `/start`, deep link `?startapp=event_<uuid>`, напоминания.

---

## Архитектура

```
Браузер / Telegram
        │ HTTPS
        ▼
   Host nginx  (infra/nginx, TLS)
        │ 127.0.0.1:8080
        ▼
   web (nginx + статика SvelteKit)
        ├── /                → собранный SPA
        ├── /api/            → api:8000
        ├── /uploads/        → api:8000 (том с файлами)
        ├── /keycloak/       → keycloak:8080
        └── /telegram/       → worker:8081 (webhook)
                                  │
                     ┌────────────┴────────────┐
                     ▼                         ▼
              api (FastAPI)             worker (aiogram)
                     │                         │
                     └──────────┬──────────────┘
                                ▼
                         db (PostgreSQL)

keycloak ── keycloak-db (PostgreSQL)
```

Сервисы разделены по зоне ответственности и общаются через HTTP и общую БД:

| Сервис | Каталог | Роль |
|---|---|---|
| `calendar_core` | `packages/calendar_core` | настройки, async engine, ORM-модели |
| `api` | `services/api` | REST API, OIDC callback, загрузка файлов, миграции |
| `worker` | `services/worker` | Telegram-бот, напоминания, webhook/health |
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
services/worker/
  worker/bot.py                aiogram, /start, HTTP health/webhook
  worker/reminders.py          напоминания 24ч / 2ч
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
# отредактируйте .env: пароли, PUBLIC_URL, при необходимости BOT_TOKEN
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

## Telegram-бот

```dotenv
BOT_TOKEN=123:ABC
BOT_USERNAME=my_calendar_bot
APP_SHORT_NAME=calendar
BOT_MODE=polling
DEV_BYPASS_AUTH=false
PUBLIC_URL=https://calendar.example.com
```

- `polling` — по умолчанию, подходит для одного сервера.
- `webhook` — воркер поднимает `/telegram/webhook`, а `web` проксирует
  `/telegram/` на `worker:8081`. Telegram требует HTTPS.
- Пустой `BOT_TOKEN` отключает бота и напоминания, но health-сервер воркера
  продолжает работать.

Deep links: `https://t.me/<bot>/<app>?startapp=event_<uuid>`.

---

## Локальная разработка без Docker

Нужны Python 3.12+, Node.js 22.12+ и PostgreSQL 16 (или `docker compose up -d db`).

```bash
make install          # venv, python-зависимости, npm ci
cp .env.example .env
make migrate          # схема БД
make api              # http://localhost:8000
make web              # http://localhost:5173, /api проксируется на :8000
make worker           # бот и напоминания (нужен BOT_TOKEN)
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
| `DATABASE_URL` | localhost | подключение API/воркера |
| `BOT_TOKEN` | пусто | Telegram-бот и напоминания |
| `BOT_MODE` | `polling` | `polling` или `webhook` |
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
| `REMINDER_INTERVAL_SEC` | 60 | период проверки напоминаний |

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
`comments`, `ideas`, `idea_likes`, `reminder_logs`.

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
- **Telegram** — HMAC-проверка `initData` и срока жизни.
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

1. Сервер с Docker и Docker Compose v2, домен, DNS A-запись.
2. Разверните код в каталог, создайте `.env`:
   ```dotenv
   ENVIRONMENT=prod
   PUBLIC_URL=https://calendar.example.com
   DEV_BYPASS_AUTH=false
   KEYCLOAK_ENABLED=true
   POSTGRES_PASSWORD=<сильный пароль>
   KEYCLOAK_DB_PASSWORD=<сильный пароль>
   KEYCLOAK_ADMIN_PASSWORD=<сильный пароль>
   BOT_TOKEN=<токен>
   BOT_USERNAME=<бот>
   APP_SHORT_NAME=<короткое имя>
   TRUST_PROXY=true
   ```
3. Запустите стек:
   ```bash
   docker compose up -d --build
   ```
4. Настройте host nginx и TLS:
   ```bash
   sudo mkdir -p /var/www/certbot
   sudo certbot certonly --webroot -w /var/www/certbot -d calendar.example.com
   sudo cp infra/nginx/calendar.conf /etc/nginx/sites-available/calendar
   sudo ln -sf /etc/nginx/sites-available/calendar /etc/nginx/sites-enabled/calendar
   sudo nginx -t && sudo systemctl reload nginx
   ```
   `infra/nginx/calendar-http.conf` — временный конфиг для первого выпуска
   сертификата.
5. Проверка:
   ```bash
   curl -fsS https://calendar.example.com/healthz
   curl -fsS https://calendar.example.com/api/v1/config
   docker compose ps
   ```

### Обновление и бэкапы

```bash
git pull
docker compose up -d --build       # миграции применятся при старте api

# бэкап БД
docker compose exec db pg_dump -U calendar calendar > backup-$(date +%F).sql
# восстановление
cat backup.sql | docker compose exec -T db psql -U calendar calendar
```

Том `uploads-data` хранит обложки — включите его в бэкап сервера.

`scripts/deploy.sh` собирает образы локально, отправляет их по SSH и
перезапускает compose на сервере (параметры — `.deploy.yml`, пример
`.deploy.example.yml`).

---

## API (кратко)

Префикс `/api/v1`, авторизация — cookie `sid`.

| Метод | Путь | Назначение |
|---|---|---|
| `GET` | `/config` | публичная конфигурация |
| `POST` | `/auth/telegram` | вход по `initData` |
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
