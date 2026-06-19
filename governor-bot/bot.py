import asyncio
import logging
from datetime import time, datetime
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from telegram.constants import ParseMode
import pytz

import storage
import analytics
import analyzer
import digest_builder
from config import load_config, get_config
from error_handler import user_friendly_digest_error
from collectors.rss import fetch_rss
from collectors.weather import fetch_weather
from collectors.youtube import fetch_youtube
from collectors.telegram_ch import collect_telegram
from collectors.max_ch import collect_max
from collectors import max_receiver
import threading

logging.basicConfig(
    format="%(asctime)s [%(levelname)s] %(message)s",
    level=logging.INFO
)

_KAMCHATKA_TZ = pytz.timezone("Asia/Kamchatka")


def _args(update: Update) -> list:
    """Извлечь аргументы команды из текста сообщения.

    Telegram запрещает кириллические /команды, поэтому мы ловим их через
    MessageHandler — а значит context.args не заполняется и парсим текст сами.
    Пример: "/тема рыба треска" -> ["рыба", "треска"].
    """
    text = (update.message.text or "").strip()
    parts = text.split()
    return parts[1:] if len(parts) > 1 else []


def _parse_channel_args(args: list):
    """('@kanal',) -> ('kanal','telegram'); ('max','kanal') -> ('kanal','max').

    None, если аргументов нет или указан max без имени канала.
    """
    if not args:
        return None
    if args[0].lower() == "max":
        if len(args) < 2:
            return None
        return args[1].lstrip("@"), "max"
    return args[0].lstrip("@"), "telegram"


def _select_for_analysis(rss_items, tg_items, mx_items, yt_items):
    """Приоритизация: региональное (Камчатка + TG + MAX), затем федеральное, затем видео."""
    regional = [i for i in (rss_items + tg_items + mx_items)
                if i.get("type") in ("regional", "telegram", "max")]
    federal = [i for i in rss_items if i.get("type") == "federal"]
    selected = regional[:22] + federal[:13] + yt_items[:5]
    return selected, len(regional), len(federal)


async def _generate_digest() -> tuple[str, int]:
    cfg = get_config()
    logging.info("Generating digest...")

    rss_items = fetch_rss()
    weather = fetch_weather(cfg["weather"]["api_key"])
    yt_items = fetch_youtube(cfg["youtube"]["api_key"])

    channels = storage.get_channels(platform="telegram")
    tg_items = collect_telegram(
        cfg["telegram"]["api_id"],
        cfg["telegram"]["api_hash"],
        cfg["telegram"]["phone"],
        channels,
    ) if channels else []

    max_channels = storage.get_channels(platform="max")
    mx_items = collect_max(max_channels) if max_channels else []

    all_items, regional_n, federal_n = _select_for_analysis(rss_items, tg_items, mx_items, yt_items)
    logging.info(f"Collected {len(rss_items + yt_items + tg_items + mx_items)} items, "
                 f"selected {len(all_items)} for analysis "
                 f"({regional_n} regional / {federal_n} federal)")

    analyzed = analyzer.analyze_items(all_items, cfg["claude"]["api_key"], cfg["governor"]["name"])
    reputation = analyzer.calculate_reputation(analyzed)
    saved = storage.get_saved_items(unincluded_only=True)

    score = reputation["score"]
    digest_time = storage.get_setting("digest_time", cfg["schedule"]["digest_time"])
    digest = digest_builder.build_digest(analyzed, weather, reputation, saved, cfg["governor"]["name"], digest_time=digest_time)

    storage.save_digest(datetime.now().strftime("%Y-%m-%d"), digest, score=score)
    storage.mark_saved_items_included()

    return digest, score


def _split_chunks(text: str, limit: int = 3500) -> list:
    """Разбить длинный текст на части по границам строк (не рвём ссылки)."""
    chunks, current = [], ""
    for line in text.split("\n"):
        if len(current) + len(line) + 1 > limit:
            chunks.append(current)
            current = ""
        current += line + "\n"
    if current.strip():
        chunks.append(current)
    return chunks


async def _safe_send(bot, chat_id: int, text: str):
    """Отправить с Markdown; если спецсимволы ломают разметку — отправить как есть."""
    for chunk in _split_chunks(text):
        try:
            await bot.send_message(chat_id=chat_id, text=chunk, parse_mode=ParseMode.MARKDOWN)
        except Exception as e:
            logging.warning(f"Markdown send failed ({e}); отправляю без форматирования")
            await bot.send_message(chat_id=chat_id, text=chunk)


async def _send_digest_to_governor(bot, chat_id: int):
    await bot.send_message(chat_id=chat_id, text="⏳ Готовлю дайджест, это займёт около минуты...")
    try:
        digest, score = await _generate_digest()

        # Alert on sharp reputation drop
        history = storage.get_digest_history(days=2)
        yesterday_score = history[1]["reputation_score"] if len(history) >= 2 else None
        if analytics.should_alert(today_score=score, yesterday_score=yesterday_score):
            alert_text = (
                f"⚠️ *РЕПУТАЦИОННЫЙ АЛЕРТ*\n\n"
                f"Резкий рост негатива!\n"
                f"Вчера: {yesterday_score}% позитив\n"
                f"Сегодня: {score}% позитив\n"
                f"Изменение: {score - yesterday_score}%\n\n"
                f"Рекомендую проверить /негатив"
            )
            await bot.send_message(chat_id=chat_id, text=alert_text, parse_mode=ParseMode.MARKDOWN)

        await _safe_send(bot, chat_id, digest)
    except Exception as e:
        logging.error(f"Digest generation error: {e}", exc_info=True)
        await bot.send_message(chat_id=chat_id, text=user_friendly_digest_error(e))


async def _scheduled_digest(context: ContextTypes.DEFAULT_TYPE):
    chat_id = storage.get_setting("governor_chat_id")
    if not chat_id:
        return
    try:
        await _send_digest_to_governor(context.bot, int(chat_id))
    except Exception as e:
        logging.critical(f"Scheduled digest failed: {e}", exc_info=True)
        try:
            await context.bot.send_message(
                chat_id=int(chat_id),
                text="⚠️ Дайджест на сегодня не сформирован из-за технической ошибки. Попробуйте /утро вручную.",
            )
        except Exception:
            logging.error("Не удалось отправить уведомление о сбое дайджеста")


def _schedule_digest(app: Application, time_str: str):
    for job in app.job_queue.get_jobs_by_name("morning_digest"):
        job.schedule_removal()
    hour, minute = map(int, time_str.split(":"))
    app.job_queue.run_daily(
        _scheduled_digest,
        time=time(hour=hour, minute=minute, tzinfo=_KAMCHATKA_TZ),
        name="morning_digest",
    )
    logging.info(f"Digest scheduled at {time_str} Kamchatka time")


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    storage.set_setting("governor_chat_id", str(chat_id))
    await update.message.reply_text(
        "🌋 *АВАЧА* — ваш личный информационный ассистент.\n\n"
        "Каждое утро в настроенное время вы получаете дайджест новостей "
        "с ИИ-анализом тональности и мониторингом настроений жителей.\n\n"
        "Напишите /помощь чтобы увидеть все команды.",
        parse_mode=ParseMode.MARKDOWN,
    )


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    digest_time = storage.get_setting("digest_time", get_config()["schedule"]["digest_time"])
    await update.message.reply_text(
        "🌋 *АВАЧА — команды*\n\n"
        f"📬 Дайджест отправляется каждый день в *{digest_time}* по Камчатке\n\n"
        "*Дайджест:*\n"
        "/утро — получить дайджест прямо сейчас\n"
        "/сейчас — новости за последний час\n"
        "/негатив — только негативные материалы\n\n"
        "*Аналитика:*\n"
        "/тема слово — новости по теме (пример: /тема рыба)\n"
        "/репутация — репутационный счёт края\n"
        "/неделя — аналитика за 7 дней\n"
        "/история — прошлые дайджесты\n\n"
        "*Управление каналами:*\n"
        "/добавить\\_канал @канал — Telegram-канал\n"
        "/добавить\\_канал max Имя — MAX-канал\n"
        "/удалить\\_канал @канал — убрать канал\n"
        "/мои\\_каналы — список каналов\n\n"
        "*Сохранения:*\n"
        "/добавить ссылка — сохранить материал\n"
        "/сохранённое — список сохранённых\n\n"
        "*Настройки:*\n"
        "/время 08:00 — изменить время дайджеста\n"
        "/время\\_сейчас — показать текущее время\n"
        "/статус — статус бота и последний дайджест",
        parse_mode=ParseMode.MARKDOWN,
    )


async def cmd_morning(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await _send_digest_to_governor(context.bot, update.effective_chat.id)


async def cmd_now(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("⏳ Собираю свежие новости за последний час...")
    cfg = get_config()
    items = fetch_rss(hours_back=1) + fetch_youtube(cfg["youtube"]["api_key"], hours_back=1)
    if not items:
        await update.message.reply_text("За последний час новых материалов не найдено.")
        return
    analyzed = analyzer.analyze_items(items, cfg["claude"]["api_key"], cfg["governor"]["name"])
    lines = [f"🕐 *Свежее за последний час* ({len(analyzed)} материалов)\n"]
    for item in analyzed[:10]:
        emoji = {"позитив": "🟢", "негатив": "🔴", "нейтрально": "⚪"}.get(item.get("sentiment"), "⚪")
        lines.append(f"{emoji} {item['title']}\n📌 {item['source']} · [читать]({item['url']})\n")
    await update.message.reply_text("\n".join(lines), parse_mode=ParseMode.MARKDOWN)


async def cmd_topic(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = _args(update)
    if not args:
        await update.message.reply_text("Использование: /тема слово\nПример: /тема рыба")
        return
    keyword = " ".join(args).lower()
    cfg = get_config()
    all_items = fetch_rss() + fetch_youtube(cfg["youtube"]["api_key"])
    matched = [i for i in all_items if keyword in i.get("title", "").lower() or keyword in i.get("summary", "").lower()]
    if not matched:
        await update.message.reply_text(f"По запросу «{keyword}» ничего не найдено за сегодня.")
        return
    analyzed = analyzer.analyze_items(matched, cfg["claude"]["api_key"], cfg["governor"]["name"])
    lines = [f"🔍 *По теме «{keyword}»* ({len(analyzed)} материалов)\n"]
    for item in analyzed[:8]:
        emoji = {"позитив": "🟢", "негатив": "🔴", "нейтрально": "⚪"}.get(item.get("sentiment"), "⚪")
        lines.append(f"{emoji} {item['title']}\n{item.get('ai_summary', '')}\n📌 {item['source']} · [читать]({item['url']})\n")
    await update.message.reply_text("\n".join(lines), parse_mode=ParseMode.MARKDOWN)


async def cmd_reputation(update: Update, context: ContextTypes.DEFAULT_TYPE):
    cfg = get_config()
    items = fetch_rss()
    analyzed = analyzer.analyze_items(items, cfg["claude"]["api_key"], cfg["governor"]["name"])
    rep = analyzer.calculate_reputation(analyzed)
    score = rep["score"]
    emoji = "🟢" if score >= 60 else "🔴" if score < 40 else "⚪"
    await update.message.reply_text(
        f"📊 *Репутация Камчатки сегодня*\n\n"
        f"{emoji} *{score}% позитив*\n"
        f"🟢 Позитивных: {rep['positive']}\n"
        f"🔴 Негативных: {rep['negative']}\n"
        f"⚪ Нейтральных: {rep['neutral']}\n"
        f"📰 Всего материалов: {rep['total']}",
        parse_mode=ParseMode.MARKDOWN,
    )


async def cmd_week(update: Update, context: ContextTypes.DEFAULT_TYPE):
    history = storage.get_digest_history(days=7)
    stats = analytics.weekly_stats(history)
    text = analytics.format_week_message(history, stats)
    await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN)


async def cmd_history(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = _args(update)
    if args:
        date_str = args[0]
        row = storage.get_digest_by_date(date_str)
        if not row:
            await update.message.reply_text(f"Дайджест за {date_str} не найден.")
            return
        header = f"📅 *Дайджест за {date_str}*\n\n"
        await _safe_send(context.bot, update.effective_chat.id, header + row["content"])
        return

    history = storage.get_digest_history(days=7)
    if not history:
        await update.message.reply_text("История дайджестов пуста.")
        return
    lines = ["📅 *История дайджестов:*\n"]
    for row in history:
        score = row.get("reputation_score")
        score_str = f" — {score}% позитив" if score is not None else ""
        lines.append(f"• {row['date']}{score_str} → /история {row['date']}")
    await update.message.reply_text("\n".join(lines), parse_mode=ParseMode.MARKDOWN)


async def cmd_negative(update: Update, context: ContextTypes.DEFAULT_TYPE):
    cfg = get_config()
    items = fetch_rss() + collect_telegram(
        cfg["telegram"]["api_id"], cfg["telegram"]["api_hash"],
        cfg["telegram"]["phone"], storage.get_channels()
    )
    analyzed = analyzer.analyze_items(items, cfg["claude"]["api_key"], cfg["governor"]["name"])
    negative = [i for i in analyzed if i.get("sentiment") == "негатив"]
    if not negative:
        await update.message.reply_text("🟢 Негативных материалов за сегодня не найдено.")
        return
    lines = [f"🔴 *Негативные материалы* ({len(negative)})\n"]
    for item in negative[:10]:
        lines.append(f"🔴 {item['title']}\n{item.get('ai_summary', '')}\n📌 {item['source']} · [читать]({item['url']})\n")
    await update.message.reply_text("\n".join(lines), parse_mode=ParseMode.MARKDOWN)


async def cmd_add_channel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    parsed = _parse_channel_args(_args(update))
    if not parsed:
        await update.message.reply_text(
            "Использование:\n"
            "/добавить\\_канал @имя\\_канала — Telegram\n"
            "/добавить\\_канал max ИмяКанала — MAX",
            parse_mode=ParseMode.MARKDOWN,
        )
        return
    username, platform = parsed
    label = "MAX" if platform == "max" else "Telegram"
    if storage.add_channel(username, platform=platform):
        await update.message.reply_text(f"✅ Канал {username} ({label}) добавлен в мониторинг.")
    else:
        await update.message.reply_text(f"⚠️ Канал {username} ({label}) уже есть в списке.")


async def cmd_remove_channel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    parsed = _parse_channel_args(_args(update))
    if not parsed:
        await update.message.reply_text(
            "Использование:\n"
            "/удалить\\_канал @имя\\_канала — Telegram\n"
            "/удалить\\_канал max ИмяКанала — MAX",
            parse_mode=ParseMode.MARKDOWN,
        )
        return
    username, platform = parsed
    label = "MAX" if platform == "max" else "Telegram"
    if storage.remove_channel(username, platform=platform):
        await update.message.reply_text(f"✅ Канал {username} ({label}) удалён из мониторинга.")
    else:
        await update.message.reply_text(f"❓ Канал {username} ({label}) не найден в вашем списке.")


async def cmd_my_channels(update: Update, context: ContextTypes.DEFAULT_TYPE):
    channels = storage.get_all_channels()
    if not channels:
        await update.message.reply_text("Список каналов пуст. Добавьте: /добавить\\_канал @канал")
        return
    label = {"telegram": "TG", "max": "MAX"}
    lines = ["📡 *Отслеживаемые каналы:*\n"]
    lines += [f"• \\[{label.get(ch['platform'], ch['platform'])}] {ch['username']}" for ch in channels]
    await update.message.reply_text("\n".join(lines), parse_mode=ParseMode.MARKDOWN)


async def cmd_save(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = _args(update)
    if not args:
        await update.message.reply_text("Использование: /добавить ссылка")
        return
    url = args[0]
    if not url.startswith("http"):
        await update.message.reply_text("⚠️ Укажите корректную ссылку, начинающуюся с http.")
        return
    title = " ".join(args[1:]) if len(args) > 1 else None
    storage.add_saved_item(url, title)
    await update.message.reply_text("✅ Материал сохранён — войдёт в следующий дайджест.")


async def cmd_saved(update: Update, context: ContextTypes.DEFAULT_TYPE):
    items = storage.get_saved_items()
    if not items:
        await update.message.reply_text("Нет сохранённых материалов.")
        return
    lines = ["🔖 *Сохранённые материалы:*\n"]
    for item in items:
        title = item.get("title") or item["url"]
        status = "✅" if item["included_in_digest"] else "⏳"
        lines.append(f"{status} [{title}]({item['url']})")
    await update.message.reply_text("\n".join(lines), parse_mode=ParseMode.MARKDOWN)


async def cmd_set_time(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = _args(update)
    if not args or not _valid_time(args[0]):
        await update.message.reply_text("Использование: /время HH:MM\nПример: /время 08:30")
        return
    new_time = args[0]
    storage.set_setting("digest_time", new_time)
    _schedule_digest(context.application, new_time)
    await update.message.reply_text(
        f"✅ Время дайджеста изменено на *{new_time}* (время Камчатки).",
        parse_mode=ParseMode.MARKDOWN,
    )


async def cmd_current_time(update: Update, context: ContextTypes.DEFAULT_TYPE):
    cfg = get_config()
    t = storage.get_setting("digest_time", cfg["schedule"]["digest_time"])
    await update.message.reply_text(
        f"⏰ Дайджест отправляется в *{t}* по времени Камчатки.",
        parse_mode=ParseMode.MARKDOWN,
    )


async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    cfg = get_config()
    history = storage.get_digest_history(days=1)
    channels_tg = len(storage.get_channels(platform="telegram"))
    channels_max = len(storage.get_channels(platform="max"))
    last = history[0] if history else None
    digest_time = storage.get_setting("digest_time", cfg["schedule"]["digest_time"])

    lines = ["📊 *Статус АВАЧА*\n"]
    if last:
        score = last.get("reputation_score")
        score_str = f" (репутация: {score}%)" if score is not None else ""
        lines.append(f"Последний дайджест: {last['date']}{score_str}")
    else:
        lines.append("Дайджесты ещё не формировались")
    lines.append(f"Каналы Telegram: {channels_tg}")
    lines.append(f"Каналы MAX: {channels_max}")
    lines.append(f"Следующий дайджест: {digest_time} по Камчатке")
    await update.message.reply_text("\n".join(lines), parse_mode=ParseMode.MARKDOWN)


def _valid_time(s: str) -> bool:
    try:
        h, m = s.split(":")
        return 0 <= int(h) <= 23 and 0 <= int(m) <= 59
    except Exception:
        return False


def main():
    cfg = load_config()
    storage.init_db()

    if not storage.get_channels():
        for ch in cfg.get("default_channels", []):
            storage.add_channel(ch)

    max_token = cfg.get("max", {}).get("bot_token")
    if max_token:
        threading.Thread(
            target=max_receiver.run_receiver, args=(max_token,), daemon=True
        ).start()
        logging.info("MAX-приёмник запущен в фоне")
    else:
        logging.info("MAX-токен не задан — приёмник MAX выключен")

    app = Application.builder().token(cfg["telegram"]["bot_token"]).build()

    # /start — латиница, работает через обычный CommandHandler.
    app.add_handler(CommandHandler("start", cmd_start))

    # Русские /команды Telegram не поддерживает как настоящие команды,
    # поэтому ловим их как текст через регулярные выражения.
    # ВАЖНО: более длинные/специфичные шаблоны идут ПЕРВЫМИ
    # (/время_сейчас раньше /время, /добавить_канал раньше /добавить),
    # т.к. внутри группы срабатывает только первый совпавший обработчик.
    russian_commands = [
        (r"^/помощь", cmd_help),
        (r"^/статус", cmd_status),
        (r"^/утро", cmd_morning),
        (r"^/сейчас", cmd_now),
        (r"^/тема", cmd_topic),
        (r"^/репутация", cmd_reputation),
        (r"^/негатив", cmd_negative),
        (r"^/неделя", cmd_week),
        (r"^/история", cmd_history),
        (r"^/добавить_канал", cmd_add_channel),
        (r"^/удалить_канал", cmd_remove_channel),
        (r"^/мои_каналы", cmd_my_channels),
        (r"^/время_сейчас", cmd_current_time),
        (r"^/сохранённое", cmd_saved),
        (r"^/добавить", cmd_save),
        (r"^/время", cmd_set_time),
    ]
    for pattern, handler in russian_commands:
        app.add_handler(MessageHandler(filters.Regex(pattern), handler))

    digest_time = storage.get_setting("digest_time", cfg["schedule"]["digest_time"])
    _schedule_digest(app, digest_time)

    logging.info("🌋 АВАЧА запущена. Ожидаю сообщений...")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
