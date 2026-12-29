from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, EmailStr, Field


DocumentType = Literal[
    "bank_statement",
    "invoice",
    "financial_report",
    "balance_sheet",
    "income_statement",
    "tax_document",
    "expense_report",
    "loan_statement",
    "other",
]

ProcessingStatus = Literal["queued", "processing", "completed", "failed"]
TransactionType = Literal["income", "expense", "transfer"]


class UserRegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserResponse(BaseModel):
    id: str
    full_name: str
    email: EmailStr
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class TransactionOut(BaseModel):
    id: str
    document_id: str
    date: Optional[str] = None
    description: str
    amount: float
    currency: str = "USD"
    type: TransactionType = "expense"
    category: str = "Uncategorized"
    page_number: int = 1
    is_unusual: bool = False
    unusual_reason: Optional[str] = None


class DocumentSummaryOut(BaseModel):
    id: str
    original_filename: str
    mime_type: str
    file_size: int
    page_count: int = 1
    doc_type: str = "other"
    status: ProcessingStatus = "queued"
    error_message: Optional[str] = None
    summary: Optional[str] = None
    key_metrics: Dict[str, Any] = Field(default_factory=dict)
    ocr_used: bool = False
    ai_provider_used: Optional[str] = None
    transaction_count: int = 0
    uploaded_at: datetime
    processed_at: Optional[datetime] = None


class DocumentDetailOut(DocumentSummaryOut):
    raw_text_preview: Optional[str] = None
    transactions: List[TransactionOut] = Field(default_factory=list)


class ChatAskRequest(BaseModel):
    question: str = Field(min_length=2, max_length=2000)
    document_id: Optional[str] = None
    session_id: Optional[str] = None


class CitationOut(BaseModel):
    document_id: str
    filename: str
    page: int
    snippet: str


class ChatMessageOut(BaseModel):
    role: Literal["user", "assistant"]
    content: str
    citations: List[CitationOut] = Field(default_factory=list)
    created_at: datetime


class ChatSessionOut(BaseModel):
    id: str
    document_id: Optional[str] = None
    title: str
    messages: List[ChatMessageOut] = Field(default_factory=list)
    updated_at: datetime


class ChatAskResponse(BaseModel):
    session_id: str
    answer: str
    citations: List[CitationOut] = Field(default_factory=list)
    grounded: bool = True

