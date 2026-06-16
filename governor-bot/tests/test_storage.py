import pytest
import storage

def test_init_db_creates_empty_channel_list(temp_db):
    assert storage.get_channels() == []

def test_add_channel_with_at_prefix(temp_db):
    result = storage.add_channel("@kamchatka24")
    assert result is True
    assert "kamchatka24" in storage.get_channels()

def test_add_channel_without_at_prefix(temp_db):
    storage.add_channel("kamgov")
    assert "kamgov" in storage.get_channels()

def test_add_duplicate_channel_returns_false(temp_db):
    storage.add_channel("@duplicate")
    assert storage.add_channel("@duplicate") is False

def test_remove_channel_returns_true(temp_db):
    storage.add_channel("@to_remove")
    assert storage.remove_channel("@to_remove") is True
    assert "to_remove" not in storage.get_channels()

def test_remove_nonexistent_channel_returns_false(temp_db):
    assert storage.remove_channel("@ghost") is False

def test_settings_set_and_get(temp_db):
    storage.set_setting("digest_time", "08:30")
    assert storage.get_setting("digest_time") == "08:30"

def test_settings_default_value(temp_db):
    assert storage.get_setting("nonexistent", "fallback") == "fallback"

def test_settings_overwrite(temp_db):
    storage.set_setting("key", "old")
    storage.set_setting("key", "new")
    assert storage.get_setting("key") == "new"

def test_save_and_get_saved_item(temp_db):
    storage.add_saved_item("https://example.com/article", "Test Article")
    items = storage.get_saved_items()
    assert len(items) == 1
    assert items[0]["url"] == "https://example.com/article"
    assert items[0]["title"] == "Test Article"

def test_get_unincluded_saved_items(temp_db):
    storage.add_saved_item("https://example.com/1")
    items = storage.get_saved_items(unincluded_only=True)
    assert len(items) == 1

def test_mark_saved_items_included(temp_db):
    storage.add_saved_item("https://example.com/2")
    storage.mark_saved_items_included()
    assert storage.get_saved_items(unincluded_only=True) == []

def test_save_digest(temp_db):
    storage.save_digest("2026-06-16", "Morning digest content here")

def test_get_governor_chat_id_default_none(temp_db):
    assert storage.get_setting("governor_chat_id") is None
