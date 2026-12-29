import json
import re
from typing import Any, Dict, List, Optional
import httpx
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_ollama import ChatOllama

from app.core.config import settings
from app.services.text_extractor import ExtractionResult

VALID_DOC_TYPES = {
    "bank_statement",
    "invoice",
    "financial_report",
    "balance_sheet",
    "income_statement",
    "tax_document",
    "expense_report",
    "loan_statement",
    "other",
}

EXTRACTION_SYSTEM_PROMPT = """You are a senior financial document analyst AI.
Analyze the provided financial document text (with [Page N] markers) and extract structured JSON.
Return ONLY valid JSON matching this exact schema (no markdown fences, no commentary):
{
  "doc_type": "one of: bank_statement, invoice, financial_report, balance_sheet, income_statement, tax_document, expense_report, loan_statement, other",
  "summary": "2-4 sentence executive summary of the document, key totals, and purpose.",
  "key_metrics": {
    "currency": "3-letter code e.g. USD, INR, EUR",
    "institution": "bank/vendor/company name or null",
    "account_masked": "last 4 digits e.g. ****1234 or null",
    "statement_period": "e.g. 2026-01-01 to 2026-01-31 or null",
    "opening_balance": number or null,
    "closing_balance": number or null,
    "total_income": number or null,
    "total_expense": number or null,
    "tax_amount": number or null
  },
  "transactions": [
    {
      "date": "YYYY-MM-DD or null",
      "description": "short merchant or line-item description",
      "amount": positive number,
      "type": "income | expense | transfer",
      "category": "Payroll | Software | Utilities | Travel | Rent | Taxes | Loan Payment | Revenue | Food & Dining | Banking Fees | Supplies | Other",
      "page_number": integer >= 1
    }
  ]
}
Never invent transactions or numbers not present in the document. If a field is unknown, use null."""


async def check_ollama_health() -> Dict[str, Any]:
    """Check whether the configured Ollama server is reachable and list available models."""
    try:
        async with httpx.AsyncClient(timeout=2.5) as client:
            resp = await client.get(f"{settings.OLLAMA_BASE_URL}/api/tags")
            if resp.status_code == 200:
                data = resp.json()
                models = [m.get("name") for m in data.get("models", []) if m.get("name")]
                return {"status": "online", "models": models, "base_url": settings.OLLAMA_BASE_URL}
            return {"status": "error", "detail": f"HTTP {resp.status_code}", "base_url": settings.OLLAMA_BASE_URL}
    except Exception as exc:
        return {"status": "offline", "detail": str(exc), "base_url": settings.OLLAMA_BASE_URL}


def _strip_json_fences(raw: str) -> str:
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def _infer_doc_type(text_lower: str, filename_lower: str) -> str:
    combined = f"{filename_lower} {text_lower[:1500]}"
    rules = [
        ("bank_statement", ["bank statement", "checking account", "opening balance", "closing balance"]),
        ("invoice", ["invoice", "bill to", "amount due", "invoice #", "due date"]),
        ("balance_sheet", ["balance sheet", "total assets", "total liabilities", "shareholders equity"]),
        ("income_statement", ["income statement", "profit and loss", "p&l", "gross profit", "operating income"]),
        ("tax_document", ["tax return", "w-2", "1099", "gst", "taxable income", "irs"]),
        ("expense_report", ["expense report", "reimbursement", "receipts"]),
        ("loan_statement", ["loan statement", "principal balance", "interest rate", "emi", "amortization"]),
        ("financial_report", ["financial report", "annual report", "quarterly report", "fiscal"]),
    ]
    for doc_type, keywords in rules:
        if any(kw in combined for kw in keywords):
            return doc_type
    return "other"


def _heuristic_fallback_extract(extraction: ExtractionResult, filename: str, doc_type_hint: Optional[str]) -> Dict[str, Any]:
    """Deterministic fallback when Ollama is offline: extracts dates, amounts, and basic transactions."""
    text = extraction.full_text
    detected_type = doc_type_hint if doc_type_hint in VALID_DOC_TYPES else _infer_doc_type(text.lower(), filename.lower())

    currency = "USD"
    if "₹" in text or "INR" in text:
        currency = "INR"
    elif "€" in text or "EUR" in text:
        currency = "EUR"
    elif "£" in text or "GBP" in text:
        currency = "GBP"

    transactions: List[Dict[str, Any]] = []
    date_pattern = r"(\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4})"
    amount_pattern = r"[-+]?\$?\s?(\d{1,3}(?:,\d{3})*(?:\.\d{2})|\d+\.\d{2})"

    for page in extraction.pages:
        for line in page.text.splitlines():
            line_clean = line.strip()
            if not line_clean:
                continue
            date_match = re.search(date_pattern, line_clean)
            amt_matches = re.findall(amount_pattern, line_clean)
            if date_match and amt_matches:
                raw_date = date_match.group(1)
                if "/" in raw_date:
                    mm, dd, yyyy = raw_date.split("/")
                    norm_date = f"{yyyy}-{mm}-{dd}"
                else:
                    norm_date = raw_date
                try:
                    amount_val = float(amt_matches[-1].replace(",", ""))
                except ValueError:
                    continue
                if amount_val <= 0:
                    continue
                lower_line = line_clean.lower()
                tx_type = "income" if any(k in lower_line for k in ["credit", "deposit", "salary", "payroll", "payment received", "refund", "revenue"]) else "expense"
                desc = re.sub(date_pattern, "", line_clean)
                desc = re.sub(r"[-+]?[\$₹€£]?\s?\d{1,3}(?:,\d{3})*(?:\.\d{2})", "", desc).strip(" -|:\t")
                transactions.append({
                    "date": norm_date,
                    "description": (desc or "Financial Transaction")[:120],
                    "amount": round(amount_val, 2),
                    "type": tx_type,
                    "category": "Revenue" if tx_type == "income" else "Other",
                    "page_number": page.page_number,
                })

    total_income = round(sum(t["amount"] for t in transactions if t["type"] == "income"), 2)
    total_expense = round(sum(t["amount"] for t in transactions if t["type"] == "expense"), 2)

    return {
        "doc_type": detected_type,
        "summary": (
            f"Processed {filename} ({extraction.page_count} page(s)) using deterministic parser "
            f"(Ollama offline). Identified {len(transactions)} transaction line items."
        ),
        "key_metrics": {
            "currency": currency,
            "institution": None,
            "account_masked": None,
            "statement_period": None,
            "opening_balance": None,
            "closing_balance": None,
            "total_income": total_income if total_income > 0 else None,
            "total_expense": total_expense if total_expense > 0 else None,
            "tax_amount": None,
        },
        "transactions": transactions[:200],
        "ai_provider_used": "heuristic_fallback",
    }


async def process_document_with_ai(
    extraction: ExtractionResult,
    filename: str,
    doc_type_hint: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Process extracted document text using LangChain + Ollama for structured financial extraction.
    Falls back to deterministic extraction if Ollama is unreachable.
    """
    ollama_status = await check_ollama_health()
    if ollama_status.get("status") != "online":
        return _heuristic_fallback_extract(extraction, filename, doc_type_hint)

    try:
        llm = ChatOllama(
            model=settings.OLLAMA_CHAT_MODEL,
            base_url=settings.OLLAMA_BASE_URL,
            temperature=0.0,
            format="json",
        )
        truncated_text = extraction.full_text[:16000]
        hint_note = f"\nUser-suggested document type: {doc_type_hint}" if doc_type_hint else ""
        messages = [
            SystemMessage(content=EXTRACTION_SYSTEM_PROMPT),
            HumanMessage(content=f"Filename: {filename}{hint_note}\n\nDocument Content:\n{truncated_text}"),
        ]
        response = await llm.ainvoke(messages)
        parsed = json.loads(_strip_json_fences(str(response.content)))

        doc_type = parsed.get("doc_type", "other")
        if doc_type not in VALID_DOC_TYPES:
            doc_type = doc_type_hint if doc_type_hint in VALID_DOC_TYPES else "other"

        transactions = []
        for tx in parsed.get("transactions", []) or []:
            try:
                amt = float(tx.get("amount", 0))
            except (TypeError, ValueError):
                continue
            if amt <= 0:
                continue
            tx_type = tx.get("type", "expense")
            if tx_type not in {"income", "expense", "transfer"}:
                tx_type = "expense"
            transactions.append({
                "date": tx.get("date"),
                "description": str(tx.get("description") or "Transaction")[:160],
                "amount": round(amt, 2),
                "type": tx_type,
                "category": str(tx.get("category") or "Other")[:60],
                "page_number": max(1, int(tx.get("page_number") or 1)),
            })

        return {
            "doc_type": doc_type,
            "summary": str(parsed.get("summary") or f"Processed {filename}."),
            "key_metrics": parsed.get("key_metrics") or {},
            "transactions": transactions,
            "ai_provider_used": f"ollama:{settings.OLLAMA_CHAT_MODEL}",
        }
    except Exception:
        return _heuristic_fallback_extract(extraction, filename, doc_type_hint)

