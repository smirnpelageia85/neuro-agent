import logging
import time
from datetime import datetime

import aiosqlite
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from config import ALLOWED_USER_IDS, DB_PATH
from memory.session import SessionMemory

logger = logging.getLogger(__name__)

_session = SessionMemory()

INSTRUCTION_PREFIX = "поручаю:"


def _is_allowed(user_id: int) -> bool:
    return user_id in ALLOWED_USER_IDS


def _chunk_text(text: str, size: int = 3500) -> list[str]:
    """Разбивает длинный текст на части для отправки в Telegram."""
    if len(text) <= size:
        return [text]
    chunks = []
    while text:
        chunks.append(text[:size])
        text = text[size:]
    return chunks


def make_router(analyst, mute_state: dict) -> Router:
    """
    Создаёт Router с командами бота.

    analyst    — экземпляр llm.analyst.Analyst
    mute_state — {"muted": False}, общий dict с bot/scheduler.py
                 (изменение здесь немедленно видно планировщику)
    """
    router = Router()

    @router.message(Command("start"))
    async def cmd_start(message: Message) -> None:
        if not _is_allowed(message.from_user.id):
            return
        await message.answer(
            "🌋 АВАЧА — ИИ-ассистент Губернатора Камчатки.\n\n"
            "Задайте вопрос или дождитесь дайджеста в 07:00.\n"
            "/помощь — список команд."
        )

    @router.message(Command("тишина", "mute"))
    async def cmd_mute(message: Message) -> None:
        if not _is_allowed(message.from_user.id):
            return
        mute_state["muted"] = not mute_state["muted"]
        if mute_state["muted"]:
            await message.answer(
                "🔕 Режим тишины включён.\n"
                "ЧС-алерты ниже M5.5 отключены. M5.5+ придут в любом случае."
            )
        else:
            await message.answer("🔔 Режим тишины отключён. Все ЧС-алерты активны.")
        logger.info(
            "mute toggled → %s by user %d", mute_state["muted"], message.from_user.id
        )

    @router.message(Command("статус"))
    async def cmd_status(message: Message) -> None:
        if not _is_allowed(message.from_user.id):
            return
        muted_text = "🔕 включён" if mute_state["muted"] else "🔔 выключен"
        await message.answer(
            f"✅ Бот работает.\n"
            f"Режим тишины: {muted_text}\n"
            f"Дайджест: ежедневно в 07:00 (Камчатка)"
        )

    @router.message(Command("история", "history"))
    async def cmd_history(message: Message) -> None:
        if not _is_allowed(message.from_user.id):
            return
        args = message.text.split(maxsplit=1)
        date_filter = args[1].strip() if len(args) > 1 else None

        async with aiosqlite.connect(DB_PATH) as db:
            if date_filter:
                try:
                    target = datetime.strptime(date_filter, "%Y-%m-%d")
                    start = target.replace(hour=0, minute=0, second=0).timestamp()
                    end = target.replace(hour=23, minute=59, second=59).timestamp()
                    async with db.execute(
                        "SELECT created_at, content FROM digests "
                        "WHERE created_at BETWEEN ? AND ? LIMIT 1",
                        (start, end),
                    ) as cur:
                        row = await cur.fetchone()
                    if row:
                        ts = datetime.fromtimestamp(row[0]).strftime("%d.%m.%Y %H:%M")
                        text = f"📅 Дайджест за {ts}:\n\n{row[1]}"
                        for chunk in _chunk_text(text):
                            await message.answer(chunk)
                    else:
                        await message.answer(
                            f"📭 Дайджест за {date_filter} не найден."
                        )
                except ValueError:
                    await message.answer(
                        "❌ Неверный формат даты. Используйте: /история 2026-06-22"
                    )
            else:
                async with db.execute(
                    "SELECT created_at, content FROM digests "
                    "ORDER BY created_at DESC LIMIT 7"
                ) as cur:
                    rows = await cur.fetchall()
                if not rows:
                    await message.answer("📭 История дайджестов пока пуста.")
                    return
                lines = []
                for i, (ts, content) in enumerate(rows, 1):
                    date_str = datetime.fromtimestamp(ts).strftime("%d.%m.%Y")
                    preview = content[:80].replace("\n", " ")
                    lines.append(f"{i}. {date_str} — {preview}...")
                text = "📚 Последние дайджесты:\n\n" + "\n".join(lines)
                text += "\n\n💡 /история 2026-06-22 — дайджест за конкретную дату"
                await message.answer(text)

    @router.message(Command("поручения"))
    async def cmd_instructions(message: Message) -> None:
        if not _is_allowed(message.from_user.id):
            return
        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute(
                "SELECT id, created_at, text FROM instructions "
                "WHERE status='confirmed' ORDER BY created_at DESC LIMIT 20"
            ) as cur:
                rows = await cur.fetchall()
        if not rows:
            await message.answer("📭 Подтверждённых поручений нет.")
            return
        lines = []
        for row_id, ts, text in rows:
            date_str = datetime.fromtimestamp(ts).strftime("%d.%m")
            lines.append(f"{row_id}. [{date_str}] {text}")
        await message.answer("📋 Активные поручения:\n\n" + "\n".join(lines))

    @router.message(Command("помощь", "help"))
    async def cmd_help(message: Message) -> None:
        if not _is_allowed(message.from_user.id):
            return
        await message.answer(
            "📖 Команды:\n\n"
            "/статус — состояние бота\n"
            "/история — последние 7 дайджестов\n"
            "/история 2026-06-22 — дайджест за дату\n"
            "/поручения — список активных поручений\n"
            "/тишина — вкл/выкл ЧС-алерты ниже M5.5\n"
            "/помощь — это сообщение\n\n"
            "Для фиксации поручения напишите:\n"
            "поручаю: <текст поручения>"
        )

    @router.message(F.text.lower().func(lambda t: t.startswith(INSTRUCTION_PREFIX)))
    async def handle_instruction(message: Message) -> None:
        if not _is_allowed(message.from_user.id):
            return
        text = message.text[len(INSTRUCTION_PREFIX):].strip()
        if not text:
            await message.answer("❌ Текст поручения не указан.")
            return
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="✅ Зафиксировать",
                        callback_data=f"inst_yes:{message.message_id}",
                    ),
                    InlineKeyboardButton(
                        text="❌ Отклонить",
                        callback_data=f"inst_no:{message.message_id}",
                    ),
                ]
            ]
        )
        await message.answer(f"📋 Зафиксировать поручение?\n\n«{text}»", reply_markup=kb)
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "INSERT INTO instructions (created_at, text, status, source_message_id) "
                "VALUES (?, ?, ?, ?)",
                (time.time(), text, "pending", message.message_id),
            )
            await db.commit()

    @router.callback_query(F.data.startswith("inst_yes:"))
    async def confirm_instruction(callback: CallbackQuery) -> None:
        msg_id = int(callback.data.split(":")[1])
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "UPDATE instructions SET status='confirmed', confirmed_at=? "
                "WHERE source_message_id=?",
                (time.time(), msg_id),
            )
            await db.commit()
        await callback.message.edit_text("✅ Поручение зафиксировано.")
        await callback.answer()

    @router.callback_query(F.data.startswith("inst_no:"))
    async def reject_instruction(callback: CallbackQuery) -> None:
        msg_id = int(callback.data.split(":")[1])
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "UPDATE instructions SET status='rejected' "
                "WHERE source_message_id=?",
                (msg_id,),
            )
            await db.commit()
        await callback.message.edit_text("❌ Поручение отклонено.")
        await callback.answer()

    @router.message(F.text & ~F.text.startswith("/"))
    async def handle_question(message: Message) -> None:
        if not _is_allowed(message.from_user.id):
            return
        if not message.text:
            return
        # Не перехватываем поручения — они обрабатываются выше
        if message.text.lower().startswith(INSTRUCTION_PREFIX):
            return
        await message.answer("🔍 Ищу... подготовлю ответ за несколько секунд.")
        _session.add("user", message.text)
        answer = await analyst.answer(
            question=message.text,
            context_items=[],
            session_history=_session.get_messages()[:-1],
        )
        _session.add("assistant", answer)
        for chunk in _chunk_text(answer):
            await message.answer(chunk)

    return router
