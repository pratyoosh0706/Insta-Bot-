from pydantic import BaseModel
from typing import Optional


class InstagramWebhookEntry(BaseModel):
    id: str
    time: int
    messaging: list[dict] = []


class InstagramWebhookPayload(BaseModel):
    object: str
    entry: list[InstagramWebhookEntry] = []


class MessageData(BaseModel):
    sender_id: str
    message_text: str
    timestamp: int


class LeadResponse(BaseModel):
    id: int
    instagram_user_id: str
    name: str
    course_interest: str
    online_offline: str
    phone: str
    needs_followup: bool
    created_at: str
