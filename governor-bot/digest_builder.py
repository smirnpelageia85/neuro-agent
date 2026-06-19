from datetime import datetime

_MONTHS_RU = {
    1: "января", 2: "февраля", 3: "марта", 4: "апреля",
    5: "мая", 6: "июня", 7: "июля", 8: "августа",
    9: "сентября", 10: "октября", 11: "ноября", 12: "декабря",
}

_SENTIMENT_EMOJI = {"позитив": "🟢", "негатив": "🔴", "нейтрально": "⚪"}


def build_digest(items: list, weather: dict, reputation: dict,
                 saved_items: list, governor_name: str,
                 digest_time: str = "07:00") -> str:
    now = datetime.now()
    date_str = f"{now.day} {_MONTHS_RU[now.month]}"

    temp = weather.get("temp")
    if temp is None:
        temp_str = weather.get("description", "данные недоступны")
    else:
        temp_str = f"+{temp}°C" if temp > 0 else f"{temp}°C"

    desc = weather.get("description", "")
    weather_icon = "☁️" if "облач" in desc or "пасмурн" in desc else "🌤️" if "перемен" in desc else "☀️"

    score = reputation.get("score", 0)
    score_emoji = "🟢" if score >= 60 else "🔴" if score < 40 else "⚪"
    sources_count = len(set(i.get("source", "") for i in items))

    urgent = [i for i in items if i.get("priority") == "высокий"]
    regional = [i for i in items if i.get("type") in ("regional", "telegram")]
    federal = [i for i in items if i.get("type") == "federal"]
    world = [i for i in items if i.get("type") == "video"]
    negative = [i for i in items if i.get("sentiment") == "негатив"]

    parts = [
        f"🌅 Доброе утро, {governor_name}.",
        "",
        f"📅 {date_str} · Петропавловск · {temp_str} {weather_icon}",
        f"📊 Репутация края: {score_emoji} {score}% позитив",
        f"📰 За ночь: {len(items)} материалов из {sources_count} источников",
    ]

    if urgent:
        parts += ["", "━━━━━━━━━━━━━━━━", "⚡ ТРЕБУЕТ ВНИМАНИЯ", "━━━━━━━━━━━━━━━━"]
        for i, item in enumerate(urgent[:3], 1):
            emoji = _SENTIMENT_EMOJI.get(item.get("sentiment"), "⚪")
            parts += [
                "",
                f"{i}️⃣ {emoji} {item['title']}",
                item.get("ai_summary", ""),
                f"📌 {item['source']} · [читать]({item['url']})",
            ]

    max_items = [i for i in items if i.get("type") == "max"]

    if regional:
        parts += ["", "━━━━━━━━━━━━━━━━", "🏔 КАМЧАТКА", "━━━━━━━━━━━━━━━━"]
        for item in regional[:5]:
            emoji = _SENTIMENT_EMOJI.get(item.get("sentiment"), "⚪")
            parts += [
                "",
                f"{emoji} {item['title']}",
                f"📌 {item['source']} · [читать]({item['url']})",
            ]

    if max_items:
        parts += ["", "━━━━━━━━━━━━━━━━", "💬 MAX-КАНАЛЫ", "━━━━━━━━━━━━━━━━"]
        for item in max_items[:3]:
            emoji = _SENTIMENT_EMOJI.get(item.get("sentiment"), "⚪")
            parts += [
                "",
                f"{emoji} {item['title']}",
                f"📌 {item['source']} · [читать]({item['url']})",
            ]

    if federal:
        parts += ["", "━━━━━━━━━━━━━━━━", "🇷🇺 ФЕДЕРАЛЬНАЯ ПОВЕСТКА", "━━━━━━━━━━━━━━━━"]
        for item in federal[:5]:
            emoji = _SENTIMENT_EMOJI.get(item.get("sentiment"), "⚪")
            parts += [
                "",
                f"{emoji} {item['title']}",
                f"📌 {item['source']} · [читать]({item['url']})",
            ]

    if world:
        parts += ["", "━━━━━━━━━━━━━━━━", "🌐 МИР И БИЗНЕС", "━━━━━━━━━━━━━━━━"]
        for item in world[:3]:
            emoji = _SENTIMENT_EMOJI.get(item.get("sentiment"), "⚪")
            parts += [
                "",
                f"{emoji} {item['title']}",
                f"📌 {item['source']} · [читать]({item['url']})",
            ]

    if saved_items:
        parts += ["", "━━━━━━━━━━━━━━━━", "⭐ ОТМЕЧЕНО ЛИЧНО", "━━━━━━━━━━━━━━━━"]
        for saved in saved_items:
            title = saved.get("title") or saved["url"]
            parts.append(f"🔖 [{title}]({saved['url']})")

    if negative:
        parts += ["", "━━━━━━━━━━━━━━━━", "💬 ГОЛОС ЖИТЕЛЕЙ", "━━━━━━━━━━━━━━━━", "Топ негативных материалов:"]
        for item in negative[:5]:
            parts += [
                "",
                f"🔴 «{item['title'][:80]}»",
                f"   📌 {item['source']}",
            ]

    parts += [
        "",
        "──────────────────",
        "💬 /тема · /репутация · /добавить · /мои\\_каналы",
        f"⏰ Следующий дайджест завтра в {digest_time}",
    ]

    return "\n".join(parts)
