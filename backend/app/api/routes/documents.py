from datetime import datetime, timezone
from typing import List, Optional
from bson import ObjectId
from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, Query, UploadFile, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.api.deps import get_current_user
from app.core.database import get_database
from app.models.schemas import DocumentDetailOut, DocumentSummaryOut, TransactionOut
from app.services.ai_processor import process_document_with_ai
from app.services.file_storage import delete_stored_file, save_validated_upload
from app.services.financial_analyzer import flag_unusual_transactions
from app.services.rag_service import delete_document_vectors, index_document_chunks
from app.services.text_extractor import extract_document_text

router = APIRouter(prefix="/documents", tags=["Documents"])


def _serialize_doc(doc: dict, tx_count: int = 0) -> DocumentSummaryOut:
    return DocumentSummaryOut(
        id=str(doc["_id"]),
        original_filename=doc["original_filename"],
        mime_type=doc["mime_type"],
        file_size=doc["file_size"],
        page_count=doc.get("page_count", 1),
        doc_type=doc.get("doc_type", "other"),
        status=doc.get("status", "queued"),
        error_message=doc.get("error_message"),
        summary=doc.get("summary"),
        key_metrics=doc.get("key_metrics", {}),
        ocr_used=doc.get("ocr_used", False),
        ai_provider_used=doc.get("ai_provider_used"),
        transaction_count=doc.get("transaction_count", tx_count),
        uploaded_at=doc["uploaded_at"],
        processed_at=doc.get("processed_at"),
    )


async def run_document_pipeline(
    db: AsyncIOMotorDatabase,
    doc_id: str,
    user_id: str,
    file_path: str,
    filename: str,
    doc_type_hint: Optional[str] = None,
) -> None:
    """Background pipeline: extract text/OCR -> AI financial extraction -> anomaly flagging -> RAG indexing."""
    oid = ObjectId(doc_id)
    await db.documents.update_one({"_id": oid}, {"$set": {"status": "processing", "error_message": None}})

    try:
        extraction = extract_document_text(file_path)
        ai_result = await process_document_with_ai(extraction, filename, doc_type_hint)

        raw_txs = ai_result.get("transactions", [])
        flagged_txs = flag_unusual_transactions(raw_txs)
        currency = (ai_result.get("key_metrics") or {}).get("currency") or "USD"

        await db.transactions.delete_many({"document_id": doc_id})
        if flagged_txs:
            tx_docs = [
                {
                    "user_id": user_id,
                    "document_id": doc_id,
                    "date": tx.get("date"),
                    "description": tx.get("description", "Transaction"),
                    "amount": float(tx.get("amount", 0)),
                    "currency": currency,
                    "type": tx.get("type", "expense"),
                    "category": tx.get("category", "Other"),
                    "page_number": int(tx.get("page_number", 1)),
                    "is_unusual": bool(tx.get("is_unusual", False)),
                    "unusual_reason": tx.get("unusual_reason"),
                }
                for tx in flagged_txs
            ]
            await db.transactions.insert_many(tx_docs)

        await index_document_chunks(
            db=db,
            user_id=user_id,
            document_id=doc_id,
            filename=filename,
            doc_type=ai_result["doc_type"],
            extraction=extraction,
        )

        await db.documents.update_one(
            {"_id": oid},
            {
                "$set": {
                    "status": "completed",
                    "doc_type": ai_result["doc_type"],
                    "summary": ai_result["summary"],
                    "key_metrics": ai_result.get("key_metrics", {}),
                    "page_count": extraction.page_count,
                    "ocr_used": extraction.ocr_used,
                    "ai_provider_used": ai_result.get("ai_provider_used"),
                    "raw_text_preview": extraction.full_text[:6000],
                    "transaction_count": len(flagged_txs),
                    "processed_at": datetime.now(timezone.utc),
                    "error_message": None,
                }
            },
        )
    except Exception as exc:
        await db.documents.update_one(
            {"_id": oid},
            {
                "$set": {
                    "status": "failed",
                    "error_message": str(exc)[:500],
                    "processed_at": datetime.now(timezone.utc),
                }
            },
        )


@router.post("/upload", response_model=DocumentSummaryOut, status_code=status.HTTP_201_CREATED)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    doc_type_hint: Optional[str] = Form(default=None),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """Upload a financial document (PDF, DOCX, TXT, Image) and queue AI processing."""
    user_id = str(current_user["_id"])
    stored_name, file_path, file_size, _ = await save_validated_upload(file, user_id)

    now = datetime.now(timezone.utc)
    doc_record = {
        "user_id": user_id,
        "original_filename": file.filename,
        "stored_filename": stored_name,
        "file_path": file_path,
        "mime_type": file.content_type or "application/octet-stream",
        "file_size": file_size,
        "page_count": 1,
        "doc_type": doc_type_hint or "other",
        "status": "queued",
        "error_message": None,
        "summary": None,
        "key_metrics": {},
        "ocr_used": False,
        "ai_provider_used": None,
        "transaction_count": 0,
        "uploaded_at": now,
        "processed_at": None,
    }
    res = await db.documents.insert_one(doc_record)
    doc_record["_id"] = res.inserted_id
    doc_id = str(res.inserted_id)

    background_tasks.add_task(
        run_document_pipeline,
        db=db,
        doc_id=doc_id,
        user_id=user_id,
        file_path=file_path,
        filename=file.filename,
        doc_type_hint=doc_type_hint,
    )

    return _serialize_doc(doc_record)


@router.get("", response_model=List[DocumentSummaryOut])
async def list_documents(
    q: Optional[str] = Query(default=None),
    doc_type: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    date_from: Optional[str] = Query(default=None),
    date_to: Optional[str] = Query(default=None),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """List, search, and filter the current user's uploaded documents."""
    user_id = str(current_user["_id"])
    query: dict = {"user_id": user_id}

    if doc_type and doc_type != "all":
        query["doc_type"] = doc_type
    if status_filter and status_filter != "all":
        query["status"] = status_filter
    if q:
        query["$or"] = [
            {"original_filename": {"$regex": q, "$options": "i"}},
            {"summary": {"$regex": q, "$options": "i"}},
        ]
    if date_from or date_to:
        date_q: dict = {}
        if date_from:
            date_q["$gte"] = datetime.fromisoformat(date_from).replace(tzinfo=timezone.utc)
        if date_to:
            date_q["$lte"] = datetime.fromisoformat(date_to).replace(hour=23, minute=59, second=59, tzinfo=timezone.utc)
        query["uploaded_at"] = date_q

    docs = await db.documents.find(query).sort("uploaded_at", -1).to_list(length=200)
    return [_serialize_doc(d) for d in docs]


@router.get("/{document_id}", response_model=DocumentDetailOut)
async def get_document_detail(
    document_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """Retrieve full extracted information, summary, and transactions for a single document."""
    if not ObjectId.is_valid(document_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    user_id = str(current_user["_id"])
    doc = await db.documents.find_one({"_id": ObjectId(document_id), "user_id": user_id})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    txs = await db.transactions.find({"document_id": document_id, "user_id": user_id}).to_list(length=500)
    tx_out = [
        TransactionOut(
            id=str(t["_id"]),
            document_id=t["document_id"],
            date=t.get("date"),
            description=t.get("description", ""),
            amount=float(t.get("amount", 0)),
            currency=t.get("currency", "USD"),
            type=t.get("type", "expense"),
            category=t.get("category", "Other"),
            page_number=int(t.get("page_number", 1)),
            is_unusual=bool(t.get("is_unusual", False)),
            unusual_reason=t.get("unusual_reason"),
        )
        for t in txs
    ]

    base = _serialize_doc(doc, len(tx_out))
    return DocumentDetailOut(
        **base.model_dump(),
        raw_text_preview=doc.get("raw_text_preview"),
        transactions=tx_out,
    )


@router.post("/{document_id}/reprocess", response_model=DocumentSummaryOut)
async def reprocess_document(
    document_id: str,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """Re-run extraction and AI processing on an existing document."""
    if not ObjectId.is_valid(document_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    user_id = str(current_user["_id"])
    doc = await db.documents.find_one({"_id": ObjectId(document_id), "user_id": user_id})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    await db.documents.update_one({"_id": doc["_id"]}, {"$set": {"status": "queued", "error_message": None}})
    doc["status"] = "queued"

    background_tasks.add_task(
        run_document_pipeline,
        db=db,
        doc_id=document_id,
        user_id=user_id,
        file_path=doc["file_path"],
        filename=doc["original_filename"],
        doc_type_hint=doc.get("doc_type"),
    )
    return _serialize_doc(doc)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """Delete a document, its extracted transactions, vector chunks, and stored file."""
    if not ObjectId.is_valid(document_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    user_id = str(current_user["_id"])
    doc = await db.documents.find_one({"_id": ObjectId(document_id), "user_id": user_id})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    await db.documents.delete_one({"_id": doc["_id"]})
    await db.transactions.delete_many({"document_id": document_id, "user_id": user_id})
    await delete_document_vectors(db, document_id)
    delete_stored_file(doc.get("file_path", ""))

