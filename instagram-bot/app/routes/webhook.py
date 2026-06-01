import logging
import traceback

from fastapi import APIRouter, Query, HTTPException
from fastapi.responses import PlainTextResponse

from app.config import get_settings
from app.database import crud
from app.services.llm_service import generate_reply
from app.services.instagram_service import send_message
from app.services.lead_service import process_lead

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/webhook", tags=["webhook"])


@router.get("")
async def verify_webhook(
    hub_mode: str = Query("", alias="hub.mode"),
    hub_verify_token: str = Query("", alias="hub.verify_token"),
    hub_challenge: int = Query(0, alias="hub.challenge"),
):
    settings = get_settings()
    if hub_mode == "subscribe" and hub_verify_token == settings.meta_verify_token:
        logger.info("Webhook verified successfully")
        return PlainTextResponse(str(hub_challenge))
    logger.warning("Webhook verification failed: token mismatch")
    raise HTTPException(status_code=403, detail="Verification failed")


@router.post("")
async def receive_webhook(payload: dict):
    settings = get_settings()

    # ──────────────────────────────────────────────
    # 1. Log the full incoming payload
    # ──────────────────────────────────────────────
    logger.info("=== WEBHOOK POST RECEIVED ===")
    logger.info("Full payload:\n%s", _pretty(payload))
    # ──────────────────────────────────────────────

    if payload.get("object") != "instagram":
        logger.warning("Received non-instagram webhook object: %s", payload.get("object"))
        return {"status": "ignored"}

    for entry in payload.get("entry", []):
        for messaging in entry.get("messaging", []):
            message = messaging.get("message", {})
            sender = messaging.get("sender", {})

            sender_id = sender.get("id")
            message_text = message.get("text", "").strip()
            timestamp = message.get("timestamp", 0)

            # ──────────────────────────────────────────
            # 2. Log sender ID and message text
            # ──────────────────────────────────────────
            logger.info("sender.id = %s", sender_id)
            logger.info("message.text = %s", message_text)
            logger.info("message timestamp = %s", timestamp)
            logger.info("messaging keys = %s", list(messaging.keys()))
            # ──────────────────────────────────────────

            if not sender_id or not message_text:
                logger.debug("Skipping — empty sender or message text")
                continue

            if message.get("is_echo", False):
                logger.debug("Skipping — echo / self-sent message")
                continue

            if await crud.message_exists(sender_id, message_text):
                logger.debug("Skipping — duplicate message from %s", sender_id)
                continue

            # ──────────────────────────────────────────
            # 3. Reply generation starts
            # ──────────────────────────────────────────
            logger.info("Generating LLM reply for %s: %.100s", sender_id, message_text)

            history = await crud.get_recent_history(sender_id, limit=6)

            try:
                reply = await generate_reply(message_text, history)
                logger.info("LLM reply generated: %.120s", reply)
            except Exception as e:
                logger.error("LLM generation failed for %s", sender_id)
                logger.error("Exception: %s\n%s", e, traceback.format_exc())
                reply = "Please share your details and our team will connect with you shortly."
            # ──────────────────────────────────────────

            await crud.save_chat_message(sender_id, message_text, reply)

            await process_lead(sender_id, message_text)

            # ──────────────────────────────────────────
            # 4. Send reply through Instagram Graph API
            # ──────────────────────────────────────────
            logger.info("Sending reply to %s via Instagram API", sender_id)
            try:
                api_resp = await send_message(sender_id, reply)
                logger.info("Instagram send-message API response: %s", api_resp)
            except Exception as e:
                logger.error("Failed to send message to %s", sender_id)
                logger.error("Exception: %s\n%s", e, traceback.format_exc())
            # ──────────────────────────────────────────

    return {"status": "received"}


def _pretty(obj: dict) -> str:
    """Compact helper to pretty-print a dict for logs."""
    import json
    return json.dumps(obj, indent=2, default=str, ensure_ascii=False)
