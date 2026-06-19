from config import USGS_ALERT_MAGNITUDE, USGS_INFO_MAGNITUDE


def classify_earthquake_level(magnitude: float) -> str | None:
    if magnitude >= USGS_ALERT_MAGNITUDE:
        return "ТРЕВОГА"
    if magnitude >= USGS_INFO_MAGNITUDE:
        return "ВНИМАНИЕ"
    return None


def format_quake_alert(magnitude: float, place: str, time_str: str, level: str) -> str:
    emoji = "🔴" if level == "ТРЕВОГА" else "🟡"
    return (
        f"{emoji} {level} — USGS\n\n"
        f"Суть: Землетрясение M{magnitude:.1f}\n"
        f"Место: {place}\n"
        f"Рекомендуемые действия: Следить за сообщениями МЧС Камчатки\n\n"
        f"Источник: USGS, {time_str}"
    )


def classify_mchs_level(text: str) -> str | None:
    text_lower = text.lower()
    if any(w in text_lower for w in ("эвакуация", "введён режим чс", "объявлена чс")):
        return "ТРЕВОГА"
    if any(w in text_lower for w in ("штормовое", "предупреждение", "ухудшение")):
        return "ВНИМАНИЕ"
    return None
