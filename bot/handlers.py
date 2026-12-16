"""Команды, приём текста и кнопки."""

from __future__ import annotations

import logging
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from telegram import Update
from telegram.constants import ChatAction
from telegram.error import BadRequest, TelegramError
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from bot import messages
from bot.config import Settings
from bot.keyboards import (
    preview_keyboard,
    rate_keyboard,
    scenario_keyboard,
    settings_keyboard,
    voice_keyboard,
)
from bot.tts import TtsError, synthesize
from bot.validation import check_text
from bot.voices import RATES, SCENARIOS, VOICES, ensure_prefs, rate_of, scenario_of, voice_of

logger = logging.getLogger(__name__)

PRIVATE = filters.ChatType.PRIVATE


def register(application: Application) -> None:
    application.add_handler(CommandHandler("start", start, filters=PRIVATE))
    application.add_handler(CommandHandler("help", help_command, filters=PRIVATE))
    application.add_handler(CommandHandler("faq", faq, filters=PRIVATE))
    application.add_handler(CommandHandler("voices", voices_command, filters=PRIVATE))
    application.add_handler(CommandHandler("settings", settings_command, filters=PRIVATE))
    application.add_handler(CommandHandler("cancel", cancel_command, filters=PRIVATE))
    application.add_handler(CallbackQueryHandler(on_callback))
    application.add_handler(MessageHandler(PRIVATE & filters.TEXT & ~filters.COMMAND, on_text))
    application.add_handler(
        MessageHandler(
            PRIVATE & (filters.PHOTO | filters.Document.ALL | filters.VOICE | filters.AUDIO | filters.Sticker.ALL | filters.VIDEO),
            on_non_text,
        )
    )
    application.add_error_handler(on_error)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    ensure_prefs(context.user_data)
    await update.effective_message.reply_text(messages.WELCOME, reply_markup=settings_keyboard())


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.effective_message.reply_text(messages.HELP)


async def faq(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.effective_message.reply_text(messages.FAQ)


async def voices_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    ensure_prefs(context.user_data)
    await update.effective_message.reply_text(
        messages.VOICES_TEXT,
        reply_markup=voice_keyboard(context.user_data["voice"]),
    )


async def settings_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    ensure_prefs(context.user_data)
    await update.effective_message.reply_text(
        _settings_body(context),
        reply_markup=settings_keyboard(),
    )


async def cancel_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.effective_message.reply_text(_clear_draft(context))


async def on_non_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.effective_message.reply_text(messages.NOT_TEXT)


async def on_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    settings: Settings = context.application.bot_data["settings"]
    text = update.message.text or ""
    check = check_text(text, settings.max_text_length)
    if not check.ok and check.code == "empty":
        await update.message.reply_text(messages.EMPTY)
        return
    if not check.ok and check.code == "too_long":
        await update.message.reply_text(messages.too_long(check, settings.max_text_length))
        return

    token = int(context.user_data.get("draft_token", 0)) + 1
    context.user_data["draft"] = text
    context.user_data["draft_token"] = token
    ensure_prefs(context.user_data)
    logger.info(
        "draft user=%s chars=%s voice=%s",
        update.effective_user.id if update.effective_user else "-",
        check.length,
        context.user_data["voice"],
    )
    await update.message.reply_text(
        messages.preview(text, voice_of(context.user_data), rate_of(context.user_data), scenario_of(context.user_data), check.privacy_hit),
        reply_markup=preview_keyboard(token),
    )


async def on_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if query is None or update.effective_chat is None or update.effective_chat.type != "private":
        return
    data = query.data or ""
    ensure_prefs(context.user_data)

    if data.startswith("do:speak:"):
        if context.user_data.get("busy"):
            await query.answer(messages.BUSY, show_alert=True)
            return
        await query.answer()
        await _speak(update, context, data.split(":", 2)[2])
        return

    await query.answer()

    if data == "do:cancel":
        await _safe_edit(query, _clear_draft(context))
        return
    if data.startswith("set:voice:"):
        key = data.split(":", 2)[2]
        if key in VOICES:
            context.user_data["voice"] = key
        await _show_current(query, context)
        return
    if data.startswith("set:rate:"):
        key = data.split(":", 2)[2]
        if key in RATES:
            context.user_data["rate"] = key
        await _show_current(query, context)
        return
    if data.startswith("set:scenario:"):
        key = data.split(":", 2)[2]
        if key in SCENARIOS:
            context.user_data["scenario"] = key
        await _show_current(query, context)
        return
    if data == "menu:voices":
        await _safe_edit(query, messages.VOICES_TEXT, voice_keyboard(context.user_data["voice"]))
        return
    if data == "menu:rates":
        await _safe_edit(
            query,
            "Скорость чтения. На слова в тексте она не влияет.",
            rate_keyboard(context.user_data["rate"]),
        )
        return
    if data == "menu:scenarios":
        await _safe_edit(
            query,
            "Сценарий — это подпись файла, а не правка текста.",
            scenario_keyboard(context.user_data["scenario"]),
        )
        return
    if data == "menu:back":
        await _show_current(query, context)


async def _speak(update: Update, context: ContextTypes.DEFAULT_TYPE, token: str) -> None:
    query = update.callback_query
    current = str(context.user_data.get("draft_token", ""))
    if token != current or not context.user_data.get("draft"):
        await _safe_edit(query, messages.STALE_BUTTON if context.user_data.get("draft") else messages.NO_DRAFT)
        return

    text = context.user_data["draft"]
    voice = voice_of(context.user_data)
    rate = rate_of(context.user_data)
    scenario = scenario_of(context.user_data)
    settings: Settings = context.application.bot_data["settings"]
    user_id = update.effective_user.id if update.effective_user else 0

    context.user_data["busy"] = True
    await _safe_edit(query, messages.GENERATING)
    path: Path | None = None
    sent = False
    try:
        await context.bot.send_chat_action(chat_id=query.message.chat_id, action=ChatAction.UPLOAD_DOCUMENT)
        path = _temp_path(scenario.file_prefix, voice.key)
        logger.info(
            "synth user=%s chars=%s voice=%s rate=%s provider=%s",
            user_id,
            len(text),
            voice.key,
            rate.key,
            settings.tts_provider,
        )
        await synthesize(text, voice, rate, settings, path)
        with path.open("rb") as audio:
            await query.message.reply_audio(
                audio=audio,
                filename=path.name,
                title=scenario.audio_title,
                performer="Голос инструкции",
                caption=messages.caption(voice, rate, scenario, len(text)),
            )
        sent = True
        context.user_data.pop("draft", None)
        await query.message.reply_text(messages.done_followup())
    except TtsError as exc:
        logger.warning("tts user=%s code=%s", user_id, exc.code)
        await query.message.reply_text(exc.user_message)
        await _resend_preview(query, context, text)
    except TelegramError:
        logger.exception("telegram send failed user=%s", user_id)
        if sent:
            return
        await query.message.reply_text(
            "Не удалось отправить аудио в Telegram. Нажмите «Озвучить» ещё раз через минуту."
        )
        await _resend_preview(query, context, text)
    finally:
        context.user_data["busy"] = False
        if path is not None:
            path.unlink(missing_ok=True)


def _temp_path(prefix: str, voice_key: str) -> Path:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    handle = tempfile.NamedTemporaryFile(
        prefix=f"{prefix}_{voice_key}_{stamp}_",
        suffix=".mp3",
        delete=False,
    )
    handle.close()
    return Path(handle.name)


async def _resend_preview(query, context: ContextTypes.DEFAULT_TYPE, text: str) -> None:
    settings: Settings = context.application.bot_data["settings"]
    check = check_text(text, settings.max_text_length)
    token = int(context.user_data.get("draft_token", 0))
    await query.message.reply_text(
        messages.preview(
            text,
            voice_of(context.user_data),
            rate_of(context.user_data),
            scenario_of(context.user_data),
            check.privacy_hit,
        ),
        reply_markup=preview_keyboard(token),
    )


def _clear_draft(context: ContextTypes.DEFAULT_TYPE) -> str:
    had = bool(context.user_data.get("draft"))
    context.user_data.pop("draft", None)
    context.user_data["draft_token"] = int(context.user_data.get("draft_token", 0)) + 1
    return messages.CANCELLED if had else messages.NOTHING_TO_CANCEL


def _settings_body(context: ContextTypes.DEFAULT_TYPE) -> str:
    return messages.settings_text(
        voice_of(context.user_data),
        rate_of(context.user_data),
        scenario_of(context.user_data),
    )


async def _show_current(query, context: ContextTypes.DEFAULT_TYPE) -> None:
    draft = context.user_data.get("draft")
    if draft:
        settings: Settings = context.application.bot_data["settings"]
        check = check_text(draft, settings.max_text_length)
        token = int(context.user_data.get("draft_token", 0))
        await _safe_edit(
            query,
            messages.preview(
                draft,
                voice_of(context.user_data),
                rate_of(context.user_data),
                scenario_of(context.user_data),
                check.privacy_hit,
            ),
            preview_keyboard(token),
        )
        return
    await _safe_edit(query, _settings_body(context), settings_keyboard())


async def _safe_edit(query, text: str, reply_markup=None) -> None:
    try:
        await query.edit_message_text(text, reply_markup=reply_markup)
    except BadRequest as exc:
        if "not modified" in str(exc).lower():
            return
        logger.warning("edit failed: %s", exc)


async def on_error(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.exception("update failed", exc_info=context.error)
    if isinstance(update, Update) and update.effective_message:
        try:
            await update.effective_message.reply_text(messages.UNEXPECTED)
        except TelegramError:
            logger.exception("failed to notify user")
