import aiosqlite
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent.parent / "instagram_bot.db"


async def get_db() -> aiosqlite.Connection:
    db = await aiosqlite.connect(str(DB_PATH))
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA journal_mode=WAL")
    await db.execute("PRAGMA foreign_keys=ON")
    return db


async def create_tables():
    db = await get_db()
    try:
        await db.executescript("""
            CREATE TABLE IF NOT EXISTS chat_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                incoming_message TEXT NOT NULL,
                bot_reply TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS leads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                instagram_user_id TEXT NOT NULL,
                name TEXT DEFAULT '',
                course_interest TEXT DEFAULT '',
                online_offline TEXT DEFAULT '',
                phone TEXT DEFAULT '',
                needs_followup INTEGER DEFAULT 0,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE INDEX IF NOT EXISTS idx_chat_user_id ON chat_history(user_id);
            CREATE INDEX IF NOT EXISTS idx_leads_user_id ON leads(instagram_user_id);
        """)
        await db.commit()
    finally:
        await db.close()
