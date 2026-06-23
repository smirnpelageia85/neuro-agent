import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from aggregator.emergency import UsgsCollector
from aggregator.rss import RssCollector
from bot.alerts import classify_earthquake_level, format_quake_alert
from config import DIGEST_HOUR_UTC, DIGEST_MINUTE_UTC

logger = logging.getLogger(__name__)

_seen_quake_ids: set[str] = set()


async def send_digest(
    bot,
    chat_id: int,
    digest_builder,
    short_term,
    long_term,
    tg_collector,
) -> None:
    """Собрать и отправить утренний дайджест."""
    try:
        tg_items = await tg_collector.collect(hours=12)
        rss_items = RssCollector().collect_all()
        all_items = tg_items + rss_items

        new_items = await short_term.filter_new(all_items)
        top_topics = await long_term.top_topics(n=5)

        digest_text = await digest_builder.build(new_items, top_topics=top_topics)
        if not digest_text:
            logger.info("Нет новых материалов для дайджеста.")
            return

        await short_term.mark_seen(new_items)
        await short_term.cleanup_old(ttl_days=7)
        await bot.send_message(chat_id, digest_text)
        logger.info("Дайджест отправлен: %d новостей", len(new_items))
    except Exception as exc:
        logger.exception("Ошибка при формировании дайджеста: %s", exc)
        try:
            await bot.send_message(
                chat_id,
                "⚠️ Дайджест не сформирован из-за технической ошибки. Попробуйте позже.",
            )
        except Exception:
            pass


async def check_emergency(bot, chat_id: int, mute_state: dict) -> None:
    """Проверить USGS и отправить алерт при землетрясении M4.5+."""
    collector = UsgsCollector()
    quakes = collector.fetch_recent()
    for quake in quakes:
        quake_id = f"usgs-{quake['place']}-{quake['time_utc'].isoformat()}"
        if quake_id in _seen_quake_ids:
            continue
        _seen_quake_ids.add(quake_id)

        level = classify_earthquake_level(quake["magnitude"])
        if level is None:
            continue

        # В режиме тишины пропускаем ВНИМАНИЕ, но ТРЕВОГА всегда доходит
        if mute_state["muted"] and level != "ТРЕВОГА":
            logger.info("Мут активен: алерт %s (M%.1f) отложен", level, quake["magnitude"])
            continue

        text = format_quake_alert(
            magnitude=quake["magnitude"],
            place=quake["place"],
            time_str=quake["time_str"],
            level=level,
        )
        await bot.send_message(chat_id, text)
        logger.info("ЧС-алерт отправлен: %s M%.1f", level, quake["magnitude"])


def setup_scheduler(
    bot,
    chat_id: int,
    digest_builder,
    short_term,
    long_term,
    tg_collector,
    mute_state: dict,
) -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler()

    scheduler.add_job(
        send_digest,
        trigger="cron",
        hour=DIGEST_HOUR_UTC,
        minute=DIGEST_MINUTE_UTC,
        kwargs={
            "bot": bot,
            "chat_id": chat_id,
            "digest_builder": digest_builder,
            "short_term": short_term,
            "long_term": long_term,
            "tg_collector": tg_collector,
        },
        id="daily_digest",
    )

    scheduler.add_job(
        check_emergency,
        trigger="interval",
        minutes=3,
        kwargs={"bot": bot, "chat_id": chat_id, "mute_state": mute_state},
        id="emergency_check",
    )

    return scheduler
