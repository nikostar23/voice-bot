"""Синтез речи: Microsoft Edge TTS по умолчанию и ElevenLabs по желанию."""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path

import httpx

from bot.config import Settings
from bot.voices import Rate, Voice

logger = logging.getLogger(__name__)


class TtsError(Exception):
    def __init__(self, code: str, user_message: str):
        super().__init__(user_message)
        self.code = code
        self.user_message = user_message


async def synthesize(
    text: str,
    voice: Voice,
    rate: Rate,
    settings: Settings,
    destination: Path,
) -> None:
    if settings.tts_provider == "elevenlabs":
        await _elevenlabs(text, voice, rate, settings, destination)
        return
    await _edge(text, voice, rate, destination)


async def _edge(text: str, voice: Voice, rate: Rate, destination: Path) -> None:
    try:
        import edge_tts
    except ImportError as exc:
        raise TtsError(
            "provider",
            "На сервере не установлен модуль озвучки. Сообщите администратору бота.",
        ) from exc

    last_error: Exception | None = None
    for attempt in range(2):
        communicate = edge_tts.Communicate(text, voice.edge_name, rate=rate.edge_rate)
        try:
            await communicate.save(str(destination))
            last_error = None
            break
        except edge_tts.exceptions.NoAudioReceived as exc:
            last_error = exc
            logger.warning("edge-tts empty audio, attempt %s", attempt + 1)
        except Exception as exc:
            last_error = exc
            logger.warning("edge-tts failed on attempt %s: %s", attempt + 1, type(exc).__name__)
        if attempt == 0:
            await asyncio.sleep(1)

    if last_error is not None:
        if type(last_error) is edge_tts.exceptions.NoAudioReceived:
            raise TtsError(
                "empty_audio",
                "Сервис озвучки не вернул аудио. Проверьте, что в тексте обычные буквы, и отправьте его ещё раз. Я не меняю текст сам.",
            ) from last_error
        raise TtsError(
            "network",
            "Не удалось связаться с сервисом озвучки. Подождите немного и отправьте текст снова.",
        ) from last_error

    if not destination.exists() or destination.stat().st_size < 128:
        raise TtsError(
            "empty_audio",
            "Сервис вернул пустой файл. Попробуйте ещё раз чуть позже.",
        )


async def _elevenlabs(
    text: str,
    voice: Voice,
    rate: Rate,
    settings: Settings,
    destination: Path,
) -> None:
    voice_id = getattr(settings, voice.elevenlabs_attr, "")
    if not voice_id:
        raise TtsError(
            "config",
            f"Для голоса «{voice.title}» не задан идентификатор ElevenLabs. Укажите его в .env или переключите TTS_PROVIDER=edge.",
        )

    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    payload = {
        "text": text,
        "model_id": settings.elevenlabs_model,
        "voice_settings": {
            "stability": 0.5,
            "similarity_boost": 0.75,
            "speed": rate.elevenlabs_speed,
        },
    }
    headers = {
        "xi-api-key": settings.elevenlabs_api_key,
        "accept": "audio/mpeg",
        "content-type": "application/json",
    }

    try:
        async with httpx.AsyncClient(timeout=120) as client:
            response = await client.post(url, headers=headers, json=payload)
    except httpx.TimeoutException as exc:
        raise TtsError(
            "network",
            "Сервис озвучки не ответил вовремя. Попробуйте ещё раз через минуту.",
        ) from exc
    except httpx.HTTPError as exc:
        logger.warning("elevenlabs connection error: %s", type(exc).__name__)
        raise TtsError(
            "network",
            "Не удалось связаться с ElevenLabs. Проверьте интернет на сервере и повторите запрос.",
        ) from exc

    if response.status_code == 401:
        raise TtsError(
            "auth",
            "Ключ ElevenLabs не подошёл. Аудио не создано.",
        )
    if response.status_code == 429:
        raise TtsError(
            "rate_limit",
            "Лимит ElevenLabs на сейчас исчерпан. Подождите и отправьте текст позже. Сокращать текст я не буду.",
        )
    if response.status_code >= 400:
        logger.warning("elevenlabs status %s", response.status_code)
        raise TtsError(
            "provider",
            "Сервис озвучки отклонил запрос. Текст я не менял. Попробуйте позже или другой голос.",
        )

    audio = response.content
    if len(audio) < 128:
        raise TtsError("empty_audio", "Сервис вернул пустой файл. Попробуйте ещё раз.")
    destination.write_bytes(audio)
