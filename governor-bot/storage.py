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
                username TEXT UNIQUE NOT NULL,
                is_active INTEGER DEFAULT 1,
                added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS digest_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS saved_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT NOT NULL,
                title TEXT,
                included_in_digest INTEGER DEFAULT 0,
                saved_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)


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


def get_channels() -> list:
    with get_db() as conn:
        rows = conn.execute(
            "SELECT username FROM channels WHERE is_active = 1"
        ).fetchall()
        return [r["username"] for r in rows]


def add_channel(username: str) -> bool:
    username = username.lstrip("@")
    try:
        with get_db() as conn:
            conn.execute("INSERT INTO channels (username) VALUES (?)", (username,))
        return True
    except sqlite3.IntegrityError:
        return False


def remove_channel(username: str) -> bool:
    username = username.lstrip("@")
    with get_db() as conn:
        cur = conn.execute(
            "UPDATE channels SET is_active = 0 WHERE username = ? AND is_active = 1",
            (username,)
        )
        return cur.rowcount > 0


def save_digest(date: str, content: str):
    with get_db() as conn:
        conn.execute(
            "INSERT INTO digest_history (date, content) VALUES (?, ?)",
            (date, content)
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
