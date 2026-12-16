"""Голоса, скорость и сценарии. Текст инструкции от этих настроек не меняется."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Voice:
    key: str
    title: str
    edge_name: str
    description: str
    fits: str
    elevenlabs_attr: str


@dataclass(frozen=True)
class Rate:
    key: str
    title: str
    edge_rate: str
    elevenlabs_speed: float


@dataclass(frozen=True)
class Scenario:
    key: str
    title: str
    file_prefix: str
    audio_title: str
    hint: str


VOICES: dict[str, Voice] = {
    "svetlana": Voice(
        key="svetlana",
        title="Светлана",
        edge_name="ru-RU-SvetlanaNeural",
        description="женский, спокойный, ровная дикция",
        fits="инструкции и памятки",
        elevenlabs_attr="elevenlabs_voice_svetlana",
    ),
    "dmitry": Voice(
        key="dmitry",
        title="Дмитрий",
        edge_name="ru-RU-DmitryNeural",
        description="мужской, чёткий, уверенный темп",
        fits="обучение и разбор шагов",
        elevenlabs_attr="elevenlabs_voice_dmitry",
    ),
}

RATES: dict[str, Rate] = {
    "slow": Rate("slow", "медленнее", "-15%", 0.85),
    "normal": Rate("normal", "обычная", "+0%", 1.0),
    "fast": Rate("fast", "быстрее", "+12%", 1.12),
}

SCENARIOS: dict[str, Scenario] = {
    "instruction": Scenario(
        key="instruction",
        title="Инструкция",
        file_prefix="instrukciya",
        audio_title="Инструкция",
        hint="Короткий порядок действий, который слушают прямо во время работы.",
    ),
    "training": Scenario(
        key="training",
        title="Обучение",
        file_prefix="obuchenie",
        audio_title="Обучение",
        hint="Объяснение шагов. Часто удобнее скорость «медленнее» — включите её сами, если нужно.",
    ),
    "memo": Scenario(
        key="memo",
        title="Памятка",
        file_prefix="pamyatka",
        audio_title="Памятка",
        hint="Список напоминаний. Текст уйдёт в озвучку целиком, без сокращения.",
    ),
}

DEFAULT_VOICE = "svetlana"
DEFAULT_RATE = "normal"
DEFAULT_SCENARIO = "instruction"


def ensure_prefs(user_data: dict) -> None:
    user_data.setdefault("voice", DEFAULT_VOICE)
    user_data.setdefault("rate", DEFAULT_RATE)
    user_data.setdefault("scenario", DEFAULT_SCENARIO)


def voice_of(user_data: dict) -> Voice:
    ensure_prefs(user_data)
    return VOICES[user_data["voice"]]


def rate_of(user_data: dict) -> Rate:
    ensure_prefs(user_data)
    return RATES[user_data["rate"]]


def scenario_of(user_data: dict) -> Scenario:
    ensure_prefs(user_data)
    return SCENARIOS[user_data["scenario"]]
