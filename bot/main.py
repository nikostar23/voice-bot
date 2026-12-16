"""Точка входа бота."""

from __future__ import annotations

import logging
import sys

from telegram import Update
from telegram.ext import Application

from bot.config import load_settings
from bot.handlers import register


def build_application(settings) -> Application:
    application = (
        Application.builder()
        .token(settings.telegram_token)
        .job_queue(None)
        .build()
    )
    application.bot_data["settings"] = settings
    register(application)
    return application


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
        stream=sys.stdout,
    )
    logging.getLogger("httpx").setLevel(logging.WARNING)
    settings = load_settings()
    logging.getLogger(__name__).info(
        "Старт бота. Озвучка: %s. Лимит текста: %s.",
        settings.tts_provider,
        settings.max_text_length,
    )
    build_application(settings).run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
