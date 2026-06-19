from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from config import ALLOWED_USER_IDS
from memory.session import SessionMemory

router = Router()

_session = SessionMemory()
_mute = False


def _is_allowed(user_id: int) -> bool:
    return user_id in ALLOWED_USER_IDS


@router.message(Command("start"))
async def cmd_start(message: Message) -> None:
    if not _is_allowed(message.from_user.id):
        return
    await message.answer(
        "Камчатка-AI готов к работе.\n\n"
        "Напишите любой вопрос или дождитесь дайджеста в 07:00."
    )


@router.message(Command("mute"))
async def cmd_mute(message: Message) -> None:
    global _mute
    if not _is_allowed(message.from_user.id):
        return
    _mute = not _mute
    status = "включён 🔕" if _mute else "выключен 🔔"
    await message.answer(f"Режим тишины {status}.")


@router.message(Command("history"))
async def cmd_history(message: Message) -> None:
    if not _is_allowed(message.from_user.id):
        return
    await message.answer("История дайджестов будет доступна здесь.")


@router.message()
async def handle_question(message: Message, analyst=None) -> None:
    if not _is_allowed(message.from_user.id):
        return
    if not message.text:
        return
    if analyst is None:
        await message.answer("Аналитик не подключён.")
        return
    _session.add("user", message.text)
    answer = await analyst.answer(
        question=message.text,
        context_items=[],
        session_history=_session.get_messages()[:-1],
    )
    _session.add("assistant", answer)
    await message.answer(answer)
