import csv
import io
from datetime import datetime, timezone
from typing import Any, Dict, List

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def generate_csv_report(transactions: List[Dict[str, Any]], doc_lookup: Dict[str, str]) -> bytes:
    """Export extracted financial transactions to a UTF-8 CSV byte buffer."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Document",
        "Date",
        "Description",
        "Type",
        "Category",
        "Amount",
        "Currency",
        "Page",
        "Unusual Flag",
        "Unusual Reason",
    ])
    for tx in transactions:
        writer.writerow([
            doc_lookup.get(tx.get("document_id", ""), tx.get("document_id", "")),
            tx.get("date") or "",
            tx.get("description") or "",
            tx.get("type") or "",
            tx.get("category") or "",
            f"{float(tx.get('amount', 0)):.2f}",
            tx.get("currency") or "USD",
            tx.get("page_number", 1),
            "Yes" if tx.get("is_unusual") else "No",
            tx.get("unusual_reason") or "",
        ])
    return output.getvalue().encode("utf-8-sig")


def generate_pdf_report(
    user_name: str,
    overview: Dict[str, Any],
    documents: List[Dict[str, Any]],
    transactions: List[Dict[str, Any]],
) -> bytes:
    """Generate a formatted PDF Financial Intelligence Summary report."""
    buffer = io.BytesIO()
    pdf = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()
    elements: List[Any] = []

    elements.append(Paragraph("Financial Document Intelligence Report", styles["Title"]))
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    elements.append(Paragraph(f"Prepared for: {user_name} | Generated: {generated_at}", styles["Normal"]))
    elements.append(Spacer(1, 14))

    # Executive Summary Table
    elements.append(Paragraph("Executive Financial Summary", styles["Heading2"]))
    summary_data = [
        ["Metric", "Value"],
        ["Total Income", f"${overview['total_income']:,.2f}"],
        ["Total Expenses", f"${overview['total_expense']:,.2f}"],
        ["Net Cash Flow", f"${overview['net_cash_flow']:,.2f}"],
        ["Total Transactions", str(overview["transaction_count"])],
        ["Unusual Transactions Flagged", str(overview["unusual_count"])],
        ["Documents Included", str(len(documents))],
    ]
    summary_table = Table(summary_data, colWidths=[240, 260])
    summary_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    elements.append(summary_table)
    elements.append(Spacer(1, 16))

    # Documents Summary
    if documents:
        elements.append(Paragraph("Processed Documents", styles["Heading2"]))
        doc_rows = [["Filename", "Type", "Status", "Pages"]]
        for d in documents[:25]:
            doc_rows.append([
                d.get("original_filename", "")[:38],
                d.get("doc_type", "other").replace("_", " ").title(),
                d.get("status", "").title(),
                str(d.get("page_count", 1)),
            ])
        doc_table = Table(doc_rows, colWidths=[230, 130, 80, 60])
        doc_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("PADDING", (0, 0), (-1, -1), 5),
        ]))
        elements.append(doc_table)
        elements.append(Spacer(1, 16))

    # Transactions Table
    if transactions:
        elements.append(Paragraph("Extracted Transactions (Up to 40 Recent)", styles["Heading2"]))
        tx_rows = [["Date", "Description", "Category", "Type", "Amount"]]
        for tx in transactions[:40]:
            tx_rows.append([
                tx.get("date") or "-",
                (tx.get("description") or "")[:36],
                (tx.get("category") or "Other")[:18],
                tx.get("type", "").title(),
                f"${float(tx.get('amount', 0)):,.2f}",
            ])
        tx_table = Table(tx_rows, colWidths=[72, 200, 95, 63, 70])
        tx_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("PADDING", (0, 0), (-1, -1), 5),
        ]))
        elements.append(tx_table)

    pdf.build(elements)
    return buffer.getvalue()

