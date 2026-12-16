"""Настройки из переменных окружения."""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass

from dotenv import load_dotenv

# Жёсткий потолок одного сообщения Telegram — 4096 символов.
# Берём меньше, чтобы вместе со служебным текстом бот не упирался в лимит,
# и чтобы один MP3 оставался коротким учебным файлом.
HARD_MAX_TEXT_LENGTH = 4000
MIN_TEXT_LENGTH = 1


@dataclass(frozen=True)
class Settings:
    telegram_token: str
    tts_provider: str
    elevenlabs_api_key: str
    elevenlabs_model: str
    elevenlabs_voice_svetlana: str
    elevenlabs_voice_dmitry: str
    max_text_length: int


def load_settings() -> Settings:
    load_dotenv()

    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        print(
            "Не задан TELEGRAM_BOT_TOKEN. Скопируйте .env.example в .env и вставьте токен бота.",
            file=sys.stderr,
        )
        raise SystemExit(1)

    provider = os.getenv("TTS_PROVIDER", "edge").strip().lower()
    if provider not in {"edge", "elevenlabs"}:
        print(
            "TTS_PROVIDER должен быть edge или elevenlabs.",
            file=sys.stderr,
        )
        raise SystemExit(1)

    raw_limit = os.getenv("MAX_TEXT_LENGTH", str(HARD_MAX_TEXT_LENGTH)).strip()
    try:
        max_text_length = int(raw_limit)
    except ValueError:
        print("MAX_TEXT_LENGTH должен быть целым числом.", file=sys.stderr)
        raise SystemExit(1)
    if max_text_length < 100:
        print("MAX_TEXT_LENGTH слишком мал: укажите число от 100 до 4000.", file=sys.stderr)
        raise SystemExit(1)
    max_text_length = min(max_text_length, HARD_MAX_TEXT_LENGTH)

    eleven_key = os.getenv("ELEVENLABS_API_KEY", "").strip()
    if provider == "elevenlabs" and not eleven_key:
        print(
            "Для TTS_PROVIDER=elevenlabs нужен ELEVENLABS_API_KEY.",
            file=sys.stderr,
        )
        raise SystemExit(1)

    return Settings(
        telegram_token=token,
        tts_provider=provider,
        elevenlabs_api_key=eleven_key,
        elevenlabs_model=os.getenv("ELEVENLABS_MODEL", "eleven_multilingual_v2").strip(),
        elevenlabs_voice_svetlana=os.getenv("ELEVENLABS_VOICE_SVETLANA", "").strip(),
        elevenlabs_voice_dmitry=os.getenv("ELEVENLABS_VOICE_DMITRY", "").strip(),
        max_text_length=max_text_length,
    )
