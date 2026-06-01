import logging
from fastapi import APIRouter, Header, HTTPException

from app.config import get_settings
from app.database.crud import get_all_leads

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["api"])


@router.get("/leads")
async def list_leads(authorization: str = Header("")):
    settings = get_settings()
    if settings.admin_api_key and authorization != f"Bearer {settings.admin_api_key}":
        raise HTTPException(status_code=403, detail="Forbidden")
    leads = await get_all_leads()
    return {"leads": leads}
