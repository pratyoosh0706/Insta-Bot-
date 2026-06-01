from app.database.connection import get_db


async def save_chat_message(user_id: str, incoming: str, reply: str):
    db = await get_db()
    try:
        await db.execute(
            "INSERT INTO chat_history (user_id, incoming_message, bot_reply) VALUES (?, ?, ?)",
            (user_id, incoming, reply),
        )
        await db.commit()
    finally:
        await db.close()


async def get_recent_history(user_id: str, limit: int = 6) -> list[dict]:
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT incoming_message, bot_reply FROM chat_history WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
            (user_id, limit),
        )
        rows = await cursor.fetchall()
        return [
            {"incoming": row["incoming_message"], "reply": row["bot_reply"]}
            for row in reversed(rows)
        ]
    finally:
        await db.close()


async def message_exists(user_id: str, message_text: str) -> bool:
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT 1 FROM chat_history WHERE user_id = ? AND incoming_message = ? ORDER BY created_at DESC LIMIT 1",
            (user_id, message_text),
        )
        row = await cursor.fetchone()
        return row is not None
    finally:
        await db.close()


async def save_lead(
    instagram_user_id: str,
    name: str = "",
    course_interest: str = "",
    online_offline: str = "",
    phone: str = "",
    needs_followup: bool = False,
):
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT id FROM leads WHERE instagram_user_id = ? ORDER BY created_at DESC LIMIT 1",
            (instagram_user_id,),
        )
        existing = await cursor.fetchone()
        if existing:
            await db.execute(
                """UPDATE leads SET name = COALESCE(NULLIF(?, ''), name),
                   course_interest = COALESCE(NULLIF(?, ''), course_interest),
                   online_offline = COALESCE(NULLIF(?, ''), online_offline),
                   phone = COALESCE(NULLIF(?, ''), phone),
                   needs_followup = MAX(needs_followup, ?)
                   WHERE id = ?""",
                (name, course_interest, online_offline, phone, int(needs_followup), existing["id"]),
            )
        else:
            await db.execute(
                """INSERT INTO leads (instagram_user_id, name, course_interest, online_offline, phone, needs_followup)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (instagram_user_id, name, course_interest, online_offline, phone, int(needs_followup)),
            )
        await db.commit()
    finally:
        await db.close()


async def get_all_leads() -> list[dict]:
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT * FROM leads ORDER BY created_at DESC"
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]
    finally:
        await db.close()
