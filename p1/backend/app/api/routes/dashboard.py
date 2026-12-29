from fastapi import APIRouter, Depends
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.api.deps import get_current_user
from app.api.routes.documents import _serialize_doc
from app.core.database import get_database
from app.services.ai_processor import check_ollama_health
from app.services.financial_analyzer import compute_financial_overview

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary")
async def get_dashboard_summary(
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """Return high-level KPIs, recent documents, financial summary, and AI runtime status."""
    user_id = str(current_user["_id"])
    docs = await db.documents.find({"user_id": user_id}).sort("uploaded_at", -1).to_list(length=200)

    status_counts = {"queued": 0, "processing": 0, "completed": 0, "failed": 0}
    for d in docs:
        st = d.get("status", "queued")
        status_counts[st] = status_counts.get(st, 0) + 1

    overview = await compute_financial_overview(db, user_id)
    ollama = await check_ollama_health()

    return {
        "total_documents": len(docs),
        "status_counts": status_counts,
        "recent_documents": [_serialize_doc(d).model_dump() for d in docs[:6]],
        "financial_overview": overview,
        "ollama_status": ollama,
    }

