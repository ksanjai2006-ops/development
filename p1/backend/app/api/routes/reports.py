from typing import Optional
from bson import ObjectId
from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.api.deps import get_current_user
from app.core.database import get_database
from app.services.financial_analyzer import compute_financial_overview
from app.services.report_generator import generate_csv_report, generate_pdf_report

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/export/csv")
async def export_csv(
    document_id: Optional[str] = Query(default=None),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """Export extracted transactions as a downloadable CSV file."""
    user_id = str(current_user["_id"])
    doc_query: dict = {"user_id": user_id}
    tx_query: dict = {"user_id": user_id}
    if document_id and ObjectId.is_valid(document_id):
        doc_query["_id"] = ObjectId(document_id)
        tx_query["document_id"] = document_id

    docs = await db.documents.find(doc_query).to_list(length=500)
    doc_lookup = {str(d["_id"]): d["original_filename"] for d in docs}
    transactions = await db.transactions.find(tx_query).sort("date", -1).to_list(length=5000)

    csv_bytes = generate_csv_report(transactions, doc_lookup)
    return Response(
        content=csv_bytes,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="financial_report.csv"'},
    )


@router.get("/export/pdf")
async def export_pdf(
    document_id: Optional[str] = Query(default=None),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """Export a formatted PDF Financial Intelligence Summary report."""
    user_id = str(current_user["_id"])
    doc_query: dict = {"user_id": user_id}
    tx_query: dict = {"user_id": user_id}
    if document_id and ObjectId.is_valid(document_id):
        doc_query["_id"] = ObjectId(document_id)
        tx_query["document_id"] = document_id

    docs = await db.documents.find(doc_query).sort("uploaded_at", -1).to_list(length=100)
    transactions = await db.transactions.find(tx_query).sort("date", -1).to_list(length=100)
    overview = await compute_financial_overview(db, user_id, document_id=document_id)

    pdf_bytes = generate_pdf_report(
        user_name=current_user.get("full_name", "User"),
        overview=overview,
        documents=docs,
        transactions=transactions,
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="financial_intelligence_report.pdf"'},
    )

