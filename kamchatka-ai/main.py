import asyncio
import logging

from aiogram import Bot, Dispatcher
from telethon import TelegramClient

from bot.handlers import make_router
from bot.scheduler import setup_scheduler
from config import (
    ALLOWED_USER_IDS,
    OPENROUTER_API_KEY,
    BOT_TOKEN,
    DB_PATH,
    GOVERNOR_CHANNELS,
    TG_API_HASH,
    TG_API_ID,
    TG_PHONE,
)
from db.models import init_db
from aggregator.telegram_ch import TelegramCollector
from llm.analyst import Analyst
from llm.digest import DigestBuilder
from memory.long_term import LongTermMemory
from memory.short_term import ShortTermMemory

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


async def main() -> None:
    await init_db(DB_PATH)

    short_term = ShortTermMemory(DB_PATH)
    long_term = LongTermMemory(DB_PATH)
    digest_builder = DigestBuilder(api_key=OPENROUTER_API_KEY)
    analyst = Analyst(api_key=OPENROUTER_API_KEY)

    tg_client = TelegramClient("kamchatka_ai_session", TG_API_ID, TG_API_HASH)
    await tg_client.start(phone=TG_PHONE)
    tg_collector = TelegramCollector(client=tg_client, channels=GOVERNOR_CHANNELS)

    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()

    # Единый shared dict — изменение в handlers немедленно видно в scheduler
    mute_state: dict = {"muted": False}

    router = make_router(analyst=analyst, mute_state=mute_state)
    dp.include_router(router)

    governor_chat_id = next(iter(ALLOWED_USER_IDS))

    scheduler = setup_scheduler(
        bot=bot,
        chat_id=governor_chat_id,
        digest_builder=digest_builder,
        short_term=short_term,
        long_term=long_term,
        tg_collector=tg_collector,
        mute_state=mute_state,
    )
    scheduler.start()
    logger.info("Камчатка-AI запущен. Губернатор: %d", governor_chat_id)

    try:
        await dp.start_polling(bot)
    finally:
        scheduler.shutdown()
        await tg_client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
