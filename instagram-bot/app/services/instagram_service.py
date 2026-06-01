import logging
import traceback

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception

from app.config import get_settings

logger = logging.getLogger(__name__)

META_GRAPH_API = "https://graph.facebook.com/v21.0"


def _is_retryable(exc: BaseException) -> bool:
    if isinstance(exc, httpx.HTTPStatusError):
        return exc.response.status_code in (429, 500, 502, 503, 504)
    return isinstance(exc, (httpx.TimeoutException, httpx.NetworkError))


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception(_is_retryable),
)
async def send_message(recipient_id: str, message_text: str) -> dict:
    settings = get_settings()
    url = f"{META_GRAPH_API}/me/messages"
    params = {"access_token": settings.meta_page_access_token}

    payload = {
        "recipient": {"id": recipient_id},
        "messaging_type": "RESPONSE",
        "message": {"text": message_text},
    }

    logger.info(
        "Calling Instagram Graph API — recipient=%s text=%.80s",
        recipient_id, message_text,
    )

    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(url, params=params, json=payload)

        try:
            data = resp.json()
        except Exception:
            data = None

        if resp.is_error:
            logger.error(
                "Instagram API error — status=%s body=%s\n%s",
                resp.status_code, data or resp.text,
                traceback.format_exc() if not data else "",
            )
            resp.raise_for_status()

        logger.info(
            "Instagram API success — recipient=%s message_id=%s response=%s",
            recipient_id, data.get("message_id") if data else "?", data,
        )
        return data
