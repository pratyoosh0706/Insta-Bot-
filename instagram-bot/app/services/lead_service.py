import logging

from app.database import crud
from app.utils.helpers import (
    detect_admission_intent,
    detect_human_escalation,
    extract_possible_name,
    extract_phone,
    extract_course_interest,
    extract_online_offline,
)

logger = logging.getLogger(__name__)


async def process_lead(user_id: str, message_text: str):
    has_intent = detect_admission_intent(message_text)
    needs_escalation = detect_human_escalation(message_text)

    if not has_intent and not needs_escalation:
        return

    name = extract_possible_name(message_text)
    phone = extract_phone(message_text)
    course = extract_course_interest(message_text)
    online_offline = extract_online_offline(message_text)

    await crud.save_lead(
        instagram_user_id=user_id,
        name=name,
        course_interest=course,
        online_offline=online_offline,
        phone=phone,
        needs_followup=needs_escalation,
    )

    if has_intent:
        logger.info("Lead captured from user %s (course=%s, phone=%s)", user_id, course, phone)
    if needs_escalation:
        logger.info("Human escalation flagged for user %s", user_id)
