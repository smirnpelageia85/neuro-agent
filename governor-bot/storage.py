import sqlite3
from contextlib import contextmanager

DB_PATH = "avacha.db"


@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    with get_db() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS channels (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                platform TEXT NOT NULL DEFAULT 'telegram',
                is_active INTEGER DEFAULT 1,
                added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(username, platform)
            );
            CREATE TABLE IF NOT EXISTS digest_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                content TEXT NOT NULL,
                reputation_score INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS saved_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT NOT NULL,
                title TEXT,
                included_in_digest INTEGER DEFAULT 0,
                saved_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS max_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                channel TEXT NOT NULL,
                message_id TEXT NOT NULL,
                text TEXT NOT NULL,
                url TEXT,
                received_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(channel, message_id)
            );
        """)
    try:
        with get_db() as conn:
            conn.execute("ALTER TABLE digest_history ADD COLUMN reputation_score INTEGER")
    except Exception:
        pass  # column already exists
    try:
        with get_db() as conn:
            conn.execute("ALTER TABLE channels ADD COLUMN platform TEXT NOT NULL DEFAULT 'telegram'")
    except Exception:
        pass  # column already exists
    with get_db() as conn:
        conn.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_channels_username_platform "
            "ON channels(username, platform)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_max_messages_channel_received "
            "ON max_messages(channel, received_at)"
        )


def get_setting(key: str, default: str = None) -> str:
    with get_db() as conn:
        row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else default


def set_setting(key: str, value: str):
    with get_db() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
            (key, value)
        )


def get_channels(platform: str = "telegram") -> list:
    with get_db() as conn:
        rows = conn.execute(
            "SELECT username FROM channels WHERE is_active = 1 AND platform = ?",
            (platform,),
        ).fetchall()
        return [r["username"] for r in rows]


def get_all_channels() -> list:
    with get_db() as conn:
        rows = conn.execute(
            "SELECT username, platform FROM channels WHERE is_active = 1 ORDER BY platform, username"
        ).fetchall()
        return [dict(r) for r in rows]


def add_channel(username: str, platform: str = "telegram") -> bool:
    username = username.lstrip("@")
    try:
        with get_db() as conn:
            conn.execute(
                "INSERT INTO channels (username, platform) VALUES (?, ?)",
                (username, platform),
            )
        return True
    except sqlite3.IntegrityError:
        return False


def remove_channel(username: str, platform: str = "telegram") -> bool:
    username = username.lstrip("@")
    with get_db() as conn:
        cur = conn.execute(
            "UPDATE channels SET is_active = 0 WHERE username = ? AND platform = ? AND is_active = 1",
            (username, platform),
        )
        return cur.rowcount > 0


def save_digest(date: str, content: str, score: int = None):
    with get_db() as conn:
        conn.execute(
            "INSERT INTO digest_history (date, content, reputation_score) VALUES (?, ?, ?)",
            (date, content, score)
        )


def add_saved_item(url: str, title: str = None):
    with get_db() as conn:
        conn.execute(
            "INSERT INTO saved_items (url, title) VALUES (?, ?)",
            (url, title)
        )


def get_saved_items(unincluded_only: bool = False) -> list:
    with get_db() as conn:
        if unincluded_only:
            rows = conn.execute(
                "SELECT * FROM saved_items WHERE included_in_digest = 0 ORDER BY saved_at DESC"
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM saved_items ORDER BY saved_at DESC LIMIT 20"
            ).fetchall()
        return [dict(r) for r in rows]


def mark_saved_items_included():
    with get_db() as conn:
        conn.execute("UPDATE saved_items SET included_in_digest = 1 WHERE included_in_digest = 0")


def get_digest_history(days: int = 7) -> list[dict]:
    if days < 1:
        raise ValueError("days must be >= 1")
    from datetime import date, timedelta
    cutoff = (date.today() - timedelta(days=days - 1)).strftime("%Y-%m-%d")
    with get_db() as conn:
        rows = conn.execute(
            "SELECT date, content, reputation_score, created_at "
            "FROM digest_history WHERE date >= ? ORDER BY date DESC",
            (cutoff,)
        ).fetchall()
    return [dict(r) for r in rows]


def get_digest_by_date(date_str: str) -> dict | None:
    with get_db() as conn:
        row = conn.execute(
            "SELECT date, content, reputation_score, created_at "
            "FROM digest_history WHERE date = ? ORDER BY created_at DESC LIMIT 1",
            (date_str,)
        ).fetchone()
    return dict(row) if row else None


def save_max_message(channel: str, message_id: str, text: str, url: str = None) -> bool:
    """Сохранить сообщение MAX в буфер. False — если такое уже есть (дубль)."""
    try:
        with get_db() as conn:
            conn.execute(
                "INSERT INTO max_messages (channel, message_id, text, url) VALUES (?, ?, ?, ?)",
                (channel, message_id, text, url),
            )
        return True
    except sqlite3.IntegrityError:
        return False


def get_max_messages(channels: list, hours_back: int = 24) -> list:
    if hours_back < 1:
        raise ValueError("hours_back must be >= 1")
    channels = list(channels)
    if not channels:
        return []
    from datetime import datetime, timedelta
    cutoff = (datetime.utcnow() - timedelta(hours=hours_back)).strftime("%Y-%m-%d %H:%M:%S")
    placeholders = ",".join("?" for _ in channels)
    with get_db() as conn:
        rows = conn.execute(
            f"SELECT channel, message_id, text, url, received_at FROM max_messages "
            f"WHERE channel IN ({placeholders}) AND received_at >= ? "
            f"ORDER BY received_at DESC",
            (*channels, cutoff),
        ).fetchall()
    return [dict(r) for r in rows]
