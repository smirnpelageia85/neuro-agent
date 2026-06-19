import os
import pytest

os.environ.setdefault("BOT_TOKEN", "x")
os.environ.setdefault("TG_API_ID", "1")
os.environ.setdefault("TG_API_HASH", "x")
os.environ.setdefault("TG_PHONE", "+7")
os.environ.setdefault("ANTHROPIC_API_KEY", "x")
os.environ.setdefault("ALLOWED_USER_IDS", "1")

from bot.alerts import classify_earthquake_level, format_quake_alert, classify_mchs_level


def test_classify_high_magnitude():
    assert classify_earthquake_level(6.2) == "ТРЕВОГА"


def test_classify_medium_magnitude():
    assert classify_earthquake_level(5.0) == "ВНИМАНИЕ"


def test_classify_low_magnitude():
    assert classify_earthquake_level(4.0) is None


def test_format_quake_alert_trevoga():
    text = format_quake_alert(
        magnitude=6.2,
        place="у берегов Камчатки",
        time_str="20.06 14:30",
        level="ТРЕВОГА",
    )
    assert "🔴 ТРЕВОГА" in text
    assert "6.2" in text
    assert "Камчатки" in text


def test_format_quake_alert_vnimanie():
    text = format_quake_alert(
        magnitude=5.1,
        place="Петропавловск-Камчатский",
        time_str="20.06 09:00",
        level="ВНИМАНИЕ",
    )
    assert "🟡 ВНИМАНИЕ" in text


def test_classify_mchs_trevoga():
    assert classify_mchs_level("Объявлена ЧС в Елизово, эвакуация населения") == "ТРЕВОГА"


def test_classify_mchs_vnimanie():
    assert classify_mchs_level("Штормовое предупреждение на побережье") == "ВНИМАНИЕ"


def test_classify_mchs_none():
    assert classify_mchs_level("Плановые учения МЧС прошли успешно") is None
