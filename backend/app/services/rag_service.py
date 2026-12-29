from typing import Any, Dict, List, Optional
import re
import numpy as np
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_ollama import ChatOllama, OllamaEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.config import settings
from app.services.ai_processor import check_ollama_health
from app.services.text_extractor import ExtractionResult

RAG_SYSTEM_PROMPT = """You are a strict financial document assistant.
Answer the user's question ONLY using the provided document excerpts.
Rules:
1. Cite the source document filename and page number in brackets like [statement.pdf, Page 2].
2. NEVER invent, estimate, or extrapolate financial figures, dates, or account details that are not explicitly in the excerpts.
3. If the excerpts do not contain enough information to answer the question, clearly state:
   "The uploaded documents do not contain information to answer this question."
"""

_chroma_client = None


def _get_chroma_collection():
    """Lazily load ChromaDB; returns None if unavailable or blocked by OS policy."""
    global _chroma_client
    try:
        import chromadb
        if _chroma_client is None:
            _chroma_client = chromadb.PersistentClient(path=str(settings.chroma_path))
        return _chroma_client.get_or_create_collection(name="financial_documents")
    except Exception:
        return None


def _cosine_similarity(a: List[float], b: List[float]) -> float:
    va = np.array(a, dtype=np.float32)
    vb = np.array(b, dtype=np.float32)
    denom = float(np.linalg.norm(va) * np.linalg.norm(vb))
    return float(np.dot(va, vb) / denom) if denom > 0 else 0.0


async def index_document_chunks(
    db: AsyncIOMotorDatabase,
    user_id: str,
    document_id: str,
    filename: str,
    doc_type: str,
    extraction: ExtractionResult,
) -> int:
    """Split extracted pages into chunks, persist in MongoDB, and embed via Ollama if online."""
    splitter = RecursiveCharacterTextSplitter(chunk_size=900, chunk_overlap=150)
    chunk_records: List[Dict[str, Any]] = []

    for page in extraction.pages:
        if not page.text.strip():
            continue
        splits = splitter.split_text(page.text)
        for idx, chunk_text in enumerate(splits):
            chunk_id = f"{document_id}_p{page.page_number}_c{idx}"
            chunk_records.append({
                "chunk_id": chunk_id,
                "user_id": user_id,
                "document_id": document_id,
                "filename": filename,
                "doc_type": doc_type,
                "page_number": page.page_number,
                "text": chunk_text,
            })

    await db.document_chunks.delete_many({"document_id": document_id})

    ollama_status = await check_ollama_health()
    if ollama_status.get("status") == "online" and chunk_records:
        try:
            embedder = OllamaEmbeddings(
                model=settings.OLLAMA_EMBED_MODEL,
                base_url=settings.OLLAMA_BASE_URL,
            )
            texts = [c["text"] for c in chunk_records]
            vectors = await embedder.aembed_documents(texts)
            for c, vec in zip(chunk_records, vectors):
                c["embedding"] = vec

            collection = _get_chroma_collection()
            if collection is not None:
                collection.upsert(
                    ids=[c["chunk_id"] for c in chunk_records],
                    embeddings=vectors,
                    documents=texts,
                    metadatas=[
                        {
                            "user_id": c["user_id"],
                            "document_id": c["document_id"],
                            "filename": c["filename"],
                            "doc_type": c["doc_type"],
                            "page_number": c["page_number"],
                        }
                        for c in chunk_records
                    ],
                )
        except Exception:
            pass

    if chunk_records:
        await db.document_chunks.insert_many(chunk_records)

    return len(chunk_records)


async def delete_document_vectors(db: AsyncIOMotorDatabase, document_id: str) -> None:
    """Remove all indexed chunks and vectors for a deleted document."""
    await db.document_chunks.delete_many({"document_id": document_id})
    collection = _get_chroma_collection()
    if collection is not None:
        try:
            collection.delete(where={"document_id": document_id})
        except Exception:
            pass


async def _keyword_fallback_retrieve(
    db: AsyncIOMotorDatabase,
    user_id: str,
    question: str,
    document_id: Optional[str],
    top_k: int = 5,
) -> List[Dict[str, Any]]:
    query_filter: Dict[str, Any] = {"user_id": user_id}
    if document_id:
        query_filter["document_id"] = document_id

    chunks = await db.document_chunks.find(query_filter).to_list(length=500)
    if not chunks:
        return []

    tokens = [
        t
        for t in re.findall(r"[a-z0-9]{2,}", question.lower())
        if t not in {"the", "and", "for", "what", "are", "was", "with", "this", "that"}
    ]
    scored = []
    for c in chunks:
        text_lower = c["text"].lower()
        score = sum(text_lower.count(tok) for tok in tokens) if tokens else 1
        scored.append((score, c))

    scored.sort(key=lambda item: item[0], reverse=True)
    top = [item[1] for item in scored[:top_k] if item[0] > 0]
    if not top and chunks:
        top = chunks[:min(2, len(chunks))]
    return top


async def answer_question_with_rag(
    db: AsyncIOMotorDatabase,
    user_id: str,
    question: str,
    document_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Retrieve relevant document chunks and generate a grounded answer with page citations."""
    retrieved_chunks: List[Dict[str, Any]] = []
    ollama_status = await check_ollama_health()

    if ollama_status.get("status") == "online":
        try:
            embedder = OllamaEmbeddings(
                model=settings.OLLAMA_EMBED_MODEL,
                base_url=settings.OLLAMA_BASE_URL,
            )
            query_vec = await embedder.aembed_query(question)
            collection = _get_chroma_collection()

            if collection is not None:
                where_filter: Dict[str, Any] = (
                    {"$and": [{"user_id": user_id}, {"document_id": document_id}]}
                    if document_id
                    else {"user_id": user_id}
                )
                results = collection.query(
                    query_embeddings=[query_vec],
                    n_results=5,
                    where=where_filter,
                )
                docs = results.get("documents", [[]])[0]
                metas = results.get("metadatas", [[]])[0]
                for text, meta in zip(docs, metas):
                    retrieved_chunks.append({
                        "document_id": meta.get("document_id", ""),
                        "filename": meta.get("filename", "Document"),
                        "page_number": int(meta.get("page_number", 1)),
                        "text": text,
                    })
            else:
                # Vector cosine similarity over MongoDB-stored embeddings
                q_filter: Dict[str, Any] = {"user_id": user_id, "embedding": {"$exists": True}}
                if document_id:
                    q_filter["document_id"] = document_id
                embedded_chunks = await db.document_chunks.find(q_filter).to_list(length=500)
                scored = [
                    (_cosine_similarity(query_vec, c["embedding"]), c)
                    for c in embedded_chunks
                ]
                scored.sort(key=lambda item: item[0], reverse=True)
                retrieved_chunks = [item[1] for item in scored[:5]]
        except Exception:
            retrieved_chunks = []

    if not retrieved_chunks:
        retrieved_chunks = await _keyword_fallback_retrieve(db, user_id, question, document_id)

    if not retrieved_chunks:
        return {
            "answer": "No processed document content was found to answer your question. Please upload and process a financial document first.",
            "citations": [],
            "grounded": True,
        }

    citations = [
        {
            "document_id": c["document_id"],
            "filename": c["filename"],
            "page": int(c["page_number"]),
            "snippet": c["text"][:220].replace("\n", " ").strip(),
        }
        for c in retrieved_chunks
    ]

    if ollama_status.get("status") == "online":
        try:
            context_block = "\n\n---\n\n".join(
                f"Source: [{c['filename']}, Page {c['page_number']}]\n{c['text']}"
                for c in retrieved_chunks
            )
            llm = ChatOllama(
                model=settings.OLLAMA_CHAT_MODEL,
                base_url=settings.OLLAMA_BASE_URL,
                temperature=0.0,
            )
            response = await llm.ainvoke([
                SystemMessage(content=RAG_SYSTEM_PROMPT),
                HumanMessage(content=f"Excerpts:\n{context_block}\n\nQuestion: {question}"),
            ])
            return {
                "answer": str(response.content).strip(),
                "citations": citations,
                "grounded": True,
            }
        except Exception:
            pass

    excerpt_lines = "\n".join(
        f"- [{c['filename']}, Page {c['page_number']}]: {c['text'][:240].replace(chr(10), ' ')}..."
        for c in retrieved_chunks[:3]
    )
    return {
        "answer": (
            "Ollama LLM is currently offline, so a generative summary could not be synthesized. "
            "However, here are the most relevant excerpts retrieved from your documents:\n\n"
            f"{excerpt_lines}"
        ),
        "citations": citations,
        "grounded": True,
    }
