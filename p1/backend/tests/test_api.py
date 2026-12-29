import io
import time
import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_health_endpoint(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["mongodb"] == "connected"
    assert "ollama" in data


def test_auth_and_protected_routes(client):
    # Unauthenticated request should fail
    unauth = client.get("/api/documents")
    assert unauth.status_code == 401

    email = f"test_{int(time.time() * 1000)}@example.com"
    reg = client.post("/api/auth/register", json={
        "full_name": "Senior Auditor",
        "email": email,
        "password": "StrongPassword123!",
    })
    assert reg.status_code == 201
    token = reg.json()["access_token"]

    # Duplicate registration should fail
    dup = client.post("/api/auth/register", json={
        "full_name": "Senior Auditor",
        "email": email,
        "password": "StrongPassword123!",
    })
    assert dup.status_code == 409

    # Login should succeed
    login = client.post("/api/auth/login", json={
        "email": email,
        "password": "StrongPassword123!",
    })
    assert login.status_code == 200
    assert login.json()["access_token"]

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == email


def test_full_document_lifecycle(client):
    email = f"lifecycle_{int(time.time() * 1000)}@example.com"
    reg = client.post("/api/auth/register", json={
        "full_name": "Finance Lead",
        "email": email,
        "password": "StrongPassword123!",
    })
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Reject disallowed extension
    bad_ext = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("malware.exe", b"MZ\x90\x00", "application/octet-stream")},
    )
    assert bad_ext.status_code == 400

    # 2. Reject spoofed PDF magic bytes
    bad_pdf = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("fake.pdf", b"not-a-real-pdf", "application/pdf")},
    )
    assert bad_pdf.status_code == 400

    # 3. Upload valid TXT bank statement
    statement_text = (
        "ACME BANK STATEMENT\n"
        "Account: ****4821\n"
        "Statement Period: 2026-01-01 to 2026-01-31\n"
        "2026-01-05 Payroll Deposit Direct Credit $8500.00\n"
        "2026-01-08 Cloud Hosting AWS $240.00\n"
        "2026-01-12 Office Supplies Staples $125.50\n"
        "2026-01-15 Duplicate Software Charge $99.00\n"
        "2026-01-15 Duplicate Software Charge $99.00\n"
        "2026-01-20 Wire Transfer Equipment $6000.00\n"
    ).encode("utf-8")

    upload = client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("jan_statement.txt", statement_text, "text/plain")},
        data={"doc_type_hint": "bank_statement"},
    )
    assert upload.status_code == 201
    doc_id = upload.json()["id"]

    # Poll briefly for background processing
    status_val = "queued"
    for _ in range(20):
        detail = client.get(f"/api/documents/{doc_id}", headers=headers)
        assert detail.status_code == 200
        status_val = detail.json()["status"]
        if status_val in {"completed", "failed"}:
            break
        time.sleep(0.25)

    assert status_val == "completed"
    detail_data = detail.json()
    assert detail_data["doc_type"] == "bank_statement"
    assert len(detail_data["transactions"]) >= 5

    # 4. Analysis overview
    analysis = client.get("/api/analysis/overview", headers=headers)
    assert analysis.status_code == 200
    a_data = analysis.json()
    assert a_data["total_income"] >= 8500.0
    assert a_data["total_expense"] > 0
    assert a_data["unusual_count"] >= 1

    # 5. Dashboard summary
    dash = client.get("/api/dashboard/summary", headers=headers)
    assert dash.status_code == 200
    assert dash.json()["total_documents"] == 1

    # 6. RAG Chat
    chat = client.post(
        "/api/chat/ask",
        headers=headers,
        json={"question": "What was the Payroll Deposit amount?", "document_id": doc_id},
    )
    assert chat.status_code == 200
    chat_data = chat.json()
    assert len(chat_data["citations"]) >= 1
    assert chat_data["citations"][0]["filename"] == "jan_statement.txt"

    # 7. CSV and PDF exports
    csv_res = client.get("/api/reports/export/csv", headers=headers)
    assert csv_res.status_code == 200
    assert "Payroll Deposit" in csv_res.text

    pdf_res = client.get("/api/reports/export/pdf", headers=headers)
    assert pdf_res.status_code == 200
    assert pdf_res.content[:5] == b"%PDF-"

    # 8. Delete document
    delete_res = client.delete(f"/api/documents/{doc_id}", headers=headers)
    assert delete_res.status_code == 204
    after_del = client.get(f"/api/documents/{doc_id}", headers=headers)
    assert after_del.status_code == 404

