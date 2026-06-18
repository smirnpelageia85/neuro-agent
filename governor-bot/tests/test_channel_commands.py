import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bot import _parse_channel_args


def test_parse_telegram_default():
    assert _parse_channel_args(["@kamgov"]) == ("kamgov", "telegram")


def test_parse_telegram_strips_at():
    assert _parse_channel_args(["kamgov"]) == ("kamgov", "telegram")


def test_parse_max_platform():
    assert _parse_channel_args(["max", "kam_max"]) == ("kam_max", "max")


def test_parse_max_case_insensitive():
    assert _parse_channel_args(["MAX", "kam_max"]) == ("kam_max", "max")


def test_parse_empty_returns_none():
    assert _parse_channel_args([]) is None


def test_parse_max_without_name_returns_none():
    assert _parse_channel_args(["max"]) is None
