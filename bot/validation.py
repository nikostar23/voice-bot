"""Проверки текста перед озвучкой. Содержательную правку текст не проходит."""

from __future__ import annotations

import re
from dataclasses import dataclass

EMAIL_RE = re.compile(r"[A-Z0-9._%+\-]+@[A-Z0-9.\-]+\.[A-Z]{2,}", re.IGNORECASE)
PHONE_RE = re.compile(r"(?:\+7|8)[\s\-]?\(?\d{3}\)?[\s\-]?\d{3}[\s\-]?\d{2}[\s\-]?\d{2}")


@dataclass(frozen=True)
class TextCheck:
    ok: bool
    code: str
    length: int
    privacy_hit: bool


def check_text(text: str | None, max_length: int) -> TextCheck:
    if text is None:
        return TextCheck(False, "empty", 0, False)
    length = len(text)
    if not text.strip():
        return TextCheck(False, "empty", length, False)
    if length > max_length:
        return TextCheck(False, "too_long", length, bool(EMAIL_RE.search(text) or PHONE_RE.search(text)))
    privacy_hit = bool(EMAIL_RE.search(text) or PHONE_RE.search(text))
    return TextCheck(True, "ok", length, privacy_hit)


def estimate_speech(length: int) -> str:
    """Грубая оценка длительности русской речи, только для подсказки пользователю."""
    if length < 500:
        return "меньше минуты"
    minutes = max(1, round(length / 850))
    if minutes % 10 == 1 and minutes % 100 != 11:
        unit = "минута"
    elif minutes % 10 in {2, 3, 4} and minutes % 100 not in {12, 13, 14}:
        unit = "минуты"
    else:
        unit = "минут"
    return f"около {minutes} {unit}"
