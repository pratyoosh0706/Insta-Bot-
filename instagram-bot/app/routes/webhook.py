import logging

from fastapi import APIRouter, Request, Query, HTTPException
from fastapi.responses import PlainTextResponse

from app.config import get_settings
from app.models.schemas import InstagramWebhookPayload, MessageData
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

            if not sender_id or not message_text:
                logger.debug("Skipping empty message or sender")
                continue

            if message.get("is_echo", False):
                logger.debug("Skipping echo/self-sent message")
                continue

            if await crud.message_exists(sender_id, message_text):
                logger.debug("Skipping duplicate message from %s", sender_id)
                continue

            logger.info("Processing message from %s: %.60s", sender_id, message_text)

            history = await crud.get_recent_history(sender_id, limit=6)

            try:
                reply = await generate_reply(message_text, history)
            except Exception as e:
                logger.error("LLM generation failed for %s: %s", sender_id, e)
                reply = "Please share your details and our team will connect with you shortly."

            await crud.save_chat_message(sender_id, message_text, reply)

            await process_lead(sender_id, message_text)

            try:
                await send_message(sender_id, reply)
            except Exception as e:
                logger.error("Failed to send message to %s: %s", sender_id, e)

    return {"status": "received"}
