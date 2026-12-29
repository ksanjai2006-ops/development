from datetime import datetime, timezone
from typing import List
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.api.deps import get_current_user
from app.core.database import get_database
from app.models.schemas import ChatAskRequest, ChatAskResponse, ChatMessageOut, ChatSessionOut, CitationOut
from app.services.rag_service import answer_question_with_rag

router = APIRouter(prefix="/chat", tags=["AI Document Chat"])


@router.get("/sessions", response_model=List[ChatSessionOut])
async def list_chat_sessions(
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """List recent AI chat sessions for the current user."""
    user_id = str(current_user["_id"])
    sessions = await db.chat_sessions.find({"user_id": user_id}).sort("updated_at", -1).to_list(length=30)
    return [
        ChatSessionOut(
            id=str(s["_id"]),
            document_id=s.get("document_id"),
            title=s.get("title", "Document Q&A"),
            messages=[
                ChatMessageOut(
                    role=m["role"],
                    content=m["content"],
                    citations=[CitationOut(**c) for c in m.get("citations", [])],
                    created_at=m["created_at"],
                )
                for m in s.get("messages", [])
            ],
            updated_at=s["updated_at"],
        )
        for s in sessions
    ]


@router.post("/ask", response_model=ChatAskResponse)
async def ask_documents(
    payload: ChatAskRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """Ask a question about uploaded financial documents using RAG with page-level citations."""
    user_id = str(current_user["_id"])
    if payload.document_id:
        if not ObjectId.is_valid(payload.document_id):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
        doc = await db.documents.find_one({"_id": ObjectId(payload.document_id), "user_id": user_id})
        if not doc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    rag_result = await answer_question_with_rag(
        db=db,
        user_id=user_id,
        question=payload.question,
        document_id=payload.document_id,
    )

    now = datetime.now(timezone.utc)
    user_msg = {"role": "user", "content": payload.question, "citations": [], "created_at": now}
    assistant_msg = {
        "role": "assistant",
        "content": rag_result["answer"],
        "citations": rag_result["citations"],
        "created_at": now,
    }

    session_id = payload.session_id
    if session_id and ObjectId.is_valid(session_id):
        existing = await db.chat_sessions.find_one({"_id": ObjectId(session_id), "user_id": user_id})
        if existing:
            await db.chat_sessions.update_one(
                {"_id": existing["_id"]},
                {"$push": {"messages": {"$each": [user_msg, assistant_msg]}}, "$set": {"updated_at": now}},
            )
        else:
            session_id = None

    if not session_id:
        title = payload.question[:48] + ("..." if len(payload.question) > 48 else "")
        res = await db.chat_sessions.insert_one({
            "user_id": user_id,
            "document_id": payload.document_id,
            "title": title,
            "messages": [user_msg, assistant_msg],
            "updated_at": now,
        })
        session_id = str(res.inserted_id)

    return ChatAskResponse(
        session_id=session_id,
        answer=rag_result["answer"],
        citations=[CitationOut(**c) for c in rag_result["citations"]],
        grounded=rag_result.get("grounded", True),
    )


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_chat_session(
    session_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    if not ObjectId.is_valid(session_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found.")
    user_id = str(current_user["_id"])
    res = await db.chat_sessions.delete_one({"_id": ObjectId(session_id), "user_id": user_id})
    if res.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found.")

