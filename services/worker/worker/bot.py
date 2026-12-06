from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from urllib.parse import quote

from aiohttp import web
from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import CommandObject, CommandStart
from aiogram.types import (
    BotCommand,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    MenuButtonWebApp,
    Message,
    WebAppInfo,
)
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application

from calendar_core.config import Settings, get_settings
from .reminders import reminder_loop

logger = logging.getLogger(__name__)
router = Router()


def _webapp_url(settings: Settings, payload: str | None = None) -> str:
    base = settings.app_url
    if not payload:
        return base
    separator = "&" if "?" in base else "?"
    return f"{base}{separator}startapp={quote(payload)}"


def _app_keyboard(
    settings: Settings, payload: str | None = None
) -> InlineKeyboardMarkup:
    url = _webapp_url(settings, payload)
    if url.startswith("https://"):
        button = InlineKeyboardButton(
            text="Открыть календарь", web_app=WebAppInfo(url=url)
        )
    else:
        button = InlineKeyboardButton(text="Открыть календарь", url=url)
    return InlineKeyboardMarkup(inline_keyboard=[[button]])


@router.message(CommandStart())
async def on_start(message: Message, command: CommandObject) -> None:
    settings = get_settings()
    payload = (
        command.args if command.args and command.args.startswith("event_") else None
    )

    if payload:
        text = (
            "Вас пригласили на событие.\n\n"
            "Откройте карточку, чтобы посмотреть детали и ответить «Иду / Думаю / Не смогу»."
        )
    else:
        text = (
            "Привет! Это социальный календарь.\n\n"
            "Создавайте планы, приглашайте друзей одной ссылкой, "
            "обсуждайте детали и получайте напоминания."
        )

    await message.answer(text, reply_markup=_app_keyboard(settings, payload))


@router.message(F.text & ~F.text.startswith("/"))
async def on_text(message: Message) -> None:
    await message.answer(
        "Откройте календарь кнопкой ниже:",
        reply_markup=_app_keyboard(get_settings()),
    )


@dataclass
class BotRuntime:
    bot: Bot | None = None
    dispatcher: Dispatcher | None = None
    polling_task: asyncio.Task | None = None
    reminder_task: asyncio.Task | None = None
    runner: web.AppRunner | None = None


async def _configure_bot(bot: Bot, settings: Settings) -> None:
    try:
        await bot.set_my_commands(
            [BotCommand(command="start", description="Открыть календарь")]
        )
        if settings.public_url.startswith("https://"):
            await bot.set_chat_menu_button(
                menu_button=MenuButtonWebApp(
                    text="Календарь", web_app=WebAppInfo(url=settings.app_url)
                )
            )
    except Exception:
        logger.exception("[bot] не удалось настроить меню")


async def _start_http_server(
    settings: Settings, runtime: BotRuntime
) -> None:
    app = web.Application()

    async def health(_: web.Request) -> web.Response:
        return web.json_response({"status": "ok", "service": "worker"})

    app.router.add_get("/healthz", health)

    if runtime.bot is not None and runtime.dispatcher is not None:
        SimpleRequestHandler(
            dispatcher=runtime.dispatcher,
            bot=runtime.bot,
            secret_token=settings.effective_webhook_secret,
        ).register(app, path="/telegram/webhook")
        setup_application(app, runtime.dispatcher, bot=runtime.bot)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, settings.host, settings.worker_port)
    await site.start()
    runtime.runner = runner
    logger.info("[worker] http on %s:%s", settings.host, settings.worker_port)


async def start_runtime(settings: Settings) -> BotRuntime:
    runtime = BotRuntime()

    if settings.bot_token:
        bot = Bot(token=settings.bot_token)
        dispatcher = Dispatcher()
        dispatcher.include_router(router)
        runtime.bot = bot
        runtime.dispatcher = dispatcher
        await _configure_bot(bot, settings)
    else:
        logger.warning("[bot] BOT_TOKEN не задан — бот и напоминания отключены")

    if runtime.bot is None:
        await _start_http_server(settings, runtime)
        return runtime

    bot = runtime.bot
    dispatcher = runtime.dispatcher
    assert dispatcher is not None

    await _start_http_server(settings, runtime)

    if settings.bot_mode == "webhook":
        if settings.public_url:
            url = f"{settings.public_url}/telegram/webhook"
            try:
                await bot.set_webhook(
                    url=url,
                    secret_token=settings.effective_webhook_secret,
                    allowed_updates=["message"],
                    drop_pending_updates=True,
                )
                logger.info("[bot] webhook установлен: %s", url)
            except Exception:
                logger.exception("[bot] не удалось установить webhook")
    else:
        try:
            await bot.delete_webhook(drop_pending_updates=False)
        except Exception:
            logger.exception("[bot] не удалось удалить webhook")
        runtime.polling_task = asyncio.create_task(
            dispatcher.start_polling(
                bot, allowed_updates=["message"], handle_signals=False
            ),
            name="bot-polling",
        )
        logger.info("[bot] режим polling")

    runtime.reminder_task = asyncio.create_task(
        reminder_loop(bot, settings), name="reminders"
    )
    return runtime


async def stop_runtime(runtime: BotRuntime) -> None:
    for task in (runtime.polling_task, runtime.reminder_task):
        if task is not None:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
    if runtime.runner is not None:
        await runtime.runner.cleanup()
    if runtime.bot is not None:
        await runtime.bot.session.close()
