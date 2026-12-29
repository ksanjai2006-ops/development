from collections import defaultdict
import math
from typing import Any, Dict, List
from motor.motor_asyncio import AsyncIOMotorDatabase


def flag_unusual_transactions(transactions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Evaluate a list of extracted transactions and flag unusual items for user review:
    - Statistical amount outliers (z-score > 2.0 within same transaction type)
    - Duplicate charges (same date, description, and amount)
    - Large round-number transfers/expenses (>= 5000)
    """
    amounts_by_type: Dict[str, List[float]] = defaultdict(list)
    seen_keys: Dict[tuple, int] = defaultdict(int)

    for tx in transactions:
        amt = float(tx.get("amount", 0))
        tx_type = tx.get("type", "expense")
        amounts_by_type[tx_type].append(amt)
        dup_key = (tx.get("date") or "", (tx.get("description") or "").lower().strip(), round(amt, 2))
        seen_keys[dup_key] += 1

    stats: Dict[str, tuple] = {}
    for tx_type, vals in amounts_by_type.items():
        if len(vals) >= 4:
            mean = sum(vals) / len(vals)
            variance = sum((v - mean) ** 2 for v in vals) / len(vals)
            std = math.sqrt(variance)
            stats[tx_type] = (mean, std)

    enriched: List[Dict[str, Any]] = []
    for tx in transactions:
        amt = float(tx.get("amount", 0))
        tx_type = tx.get("type", "expense")
        reasons: List[str] = []

        if tx_type in stats:
            mean, std = stats[tx_type]
            if std > 0 and amt > mean + 2.0 * std and amt >= 100:
                reasons.append(f"Significantly above average {tx_type} (${mean:,.2f})")

        dup_key = (tx.get("date") or "", (tx.get("description") or "").lower().strip(), round(amt, 2))
        if seen_keys[dup_key] > 1:
            reasons.append("Potential duplicate transaction")

        if amt >= 5000 and amt % 500 == 0:
            reasons.append("High-value round amount")

        tx_copy = dict(tx)
        tx_copy["is_unusual"] = len(reasons) > 0
        tx_copy["unusual_reason"] = "; ".join(reasons) if reasons else None
        enriched.append(tx_copy)

    return enriched


async def compute_financial_overview(
    db: AsyncIOMotorDatabase,
    user_id: str,
    document_id: str | None = None,
) -> Dict[str, Any]:
    """Compute portfolio or per-document income, expense, monthly trends, category breakdown, and anomalies."""
    query: Dict[str, Any] = {"user_id": user_id}
    if document_id:
        query["document_id"] = document_id

    transactions = await db.transactions.find(query).sort("date", 1).to_list(length=5000)

    total_income = 0.0
    total_expense = 0.0
    monthly_map: Dict[str, Dict[str, float]] = defaultdict(lambda: {"income": 0.0, "expense": 0.0})
    category_map: Dict[str, float] = defaultdict(float)
    unusual_items: List[Dict[str, Any]] = []

    for tx in transactions:
        amt = float(tx.get("amount", 0))
        tx_type = tx.get("type", "expense")
        date_str = tx.get("date") or ""
        month_key = date_str[:7] if len(date_str) >= 7 and date_str[4] == "-" else "Unspecified"
        category = tx.get("category") or "Other"

        if tx_type == "income":
            total_income += amt
            monthly_map[month_key]["income"] += amt
        elif tx_type == "expense":
            total_expense += amt
            monthly_map[month_key]["expense"] += amt
            category_map[category] += amt

        if tx.get("is_unusual"):
            unusual_items.append({
                "id": str(tx["_id"]),
                "document_id": tx["document_id"],
                "date": tx.get("date"),
                "description": tx.get("description", ""),
                "amount": round(amt, 2),
                "currency": tx.get("currency", "USD"),
                "type": tx_type,
                "category": category,
                "unusual_reason": tx.get("unusual_reason"),
            })

    monthly_series = [
        {
            "month": month,
            "income": round(vals["income"], 2),
            "expense": round(vals["expense"], 2),
            "net": round(vals["income"] - vals["expense"], 2),
        }
        for month, vals in sorted(monthly_map.items())
    ]

    category_breakdown = [
        {"category": cat, "amount": round(val, 2)}
        for cat, val in sorted(category_map.items(), key=lambda x: x[1], reverse=True)
    ]

    return {
        "total_income": round(total_income, 2),
        "total_expense": round(total_expense, 2),
        "net_cash_flow": round(total_income - total_expense, 2),
        "transaction_count": len(transactions),
        "unusual_count": len(unusual_items),
        "monthly_series": monthly_series,
        "category_breakdown": category_breakdown,
        "unusual_transactions": unusual_items[:50],
    }

