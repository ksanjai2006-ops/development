from typing import Optional
from fastapi import APIRouter, Depends, Query
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.api.deps import get_current_user
from app.core.database import get_database
from app.services.financial_analyzer import compute_financial_overview

router = APIRouter(prefix="/analysis", tags=["Financial Analysis"])


@router.get("/overview")
async def get_analysis_overview(
    document_id: Optional[str] = Query(default=None),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """Return income/expense totals, monthly trends, category breakdowns, and unusual transactions."""
    user_id = str(current_user["_id"])
    return await compute_financial_overview(db, user_id, document_id=document_id)

