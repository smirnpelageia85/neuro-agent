import aiosqlite

CREATE_SEEN_ITEMS = """
CREATE TABLE IF NOT EXISTS seen_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    content_hash TEXT NOT NULL UNIQUE,
    source TEXT NOT NULL,
    shown_at REAL NOT NULL
)
"""

CREATE_DIGESTS = """
CREATE TABLE IF NOT EXISTS digests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at REAL NOT NULL,
    content TEXT NOT NULL
)
"""

CREATE_ALERTS = """
CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at REAL NOT NULL,
    level TEXT NOT NULL,
    source TEXT NOT NULL,
    content TEXT NOT NULL
)
"""

CREATE_TOPIC_COUNTERS = """
CREATE TABLE IF NOT EXISTS topic_counters (
    topic TEXT PRIMARY KEY,
    count INTEGER NOT NULL DEFAULT 0,
    last_asked REAL NOT NULL
)
"""

CREATE_INSTRUCTIONS = """
CREATE TABLE IF NOT EXISTS instructions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at REAL NOT NULL,
    text TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    confirmed_at REAL,
    source_message_id INTEGER
)
"""


async def init_db(db_path: str) -> None:
    async with aiosqlite.connect(db_path) as conn:
        await conn.execute(CREATE_SEEN_ITEMS)
        await conn.execute(CREATE_DIGESTS)
        await conn.execute(CREATE_ALERTS)
        await conn.execute(CREATE_TOPIC_COUNTERS)
        await conn.execute(CREATE_INSTRUCTIONS)
        await conn.commit()
