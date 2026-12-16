"""Клавиатуры под сообщение с текстом и под настройки."""

from __future__ import annotations

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from bot.voices import RATES, SCENARIOS, VOICES


def preview_keyboard(token: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("Озвучить", callback_data=f"do:speak:{token}")],
            [
                InlineKeyboardButton("Голос", callback_data="menu:voices"),
                InlineKeyboardButton("Скорость", callback_data="menu:rates"),
            ],
            [InlineKeyboardButton("Сценарий", callback_data="menu:scenarios")],
            [InlineKeyboardButton("Убрать текст", callback_data="do:cancel")],
        ]
    )


def voice_keyboard(current: str) -> InlineKeyboardMarkup:
    rows = []
    for voice in VOICES.values():
        mark = "✓ " if voice.key == current else ""
        rows.append(
            [InlineKeyboardButton(f"{mark}{voice.title}", callback_data=f"set:voice:{voice.key}")]
        )
    rows.append([InlineKeyboardButton("Назад", callback_data="menu:back")])
    return InlineKeyboardMarkup(rows)


def rate_keyboard(current: str) -> InlineKeyboardMarkup:
    rows = []
    for rate in RATES.values():
        mark = "✓ " if rate.key == current else ""
        rows.append(
            [InlineKeyboardButton(f"{mark}{rate.title.capitalize()}", callback_data=f"set:rate:{rate.key}")]
        )
    rows.append([InlineKeyboardButton("Назад", callback_data="menu:back")])
    return InlineKeyboardMarkup(rows)


def scenario_keyboard(current: str) -> InlineKeyboardMarkup:
    rows = []
    for scenario in SCENARIOS.values():
        mark = "✓ " if scenario.key == current else ""
        rows.append(
            [
                InlineKeyboardButton(
                    f"{mark}{scenario.title}",
                    callback_data=f"set:scenario:{scenario.key}",
                )
            ]
        )
    rows.append([InlineKeyboardButton("Назад", callback_data="menu:back")])
    return InlineKeyboardMarkup(rows)


def settings_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("Голос", callback_data="menu:voices"),
                InlineKeyboardButton("Скорость", callback_data="menu:rates"),
            ],
            [InlineKeyboardButton("Сценарий", callback_data="menu:scenarios")],
        ]
    )
