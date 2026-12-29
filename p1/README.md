# AI-Powered Financial Document Intelligence System

A full-stack financial document processing, analysis, and RAG-powered Q&A application built with **React.js + Bootstrap 5 + Chart.js**, **Python + FastAPI**, **MongoDB**, and **LangChain + Ollama + ChromaDB**.

---

## Features

- **User Dashboard**: Total documents, processing status breakdown, total income/expenses, unusual transaction alerts, monthly cash-flow charts, and live Ollama runtime status.
- **Secure Document Upload**: Drag-and-drop uploads for `PDF`, `DOCX`, `TXT`, and images (`PNG`, `JPG`, `WEBP`) with extension, MIME, magic-byte, and file-size validation, plus upload progress.
- **AI & OCR Processing**: Extracts text from native PDFs, Word documents, and text files, with automatic `RapidOCR` fallback for scanned PDFs and images. Classifies documents, generates executive summaries, and extracts structured financial metrics and transactions via LangChain + Ollama (with a deterministic fallback parser when Ollama is offline).
- **AI Chat with Documents (RAG)**: Ask natural-language questions across all documents or a specific document, powered by LangChain + ChromaDB + Ollama with `[filename, Page N]` citations and strict no-hallucination grounding.
- **Financial Analysis & Anomaly Detection**: Monthly income vs. expense trends, expense category breakdowns, and automated flagging of statistical outliers, duplicate charges, and large round-number transfers.
- **Document Management**: Search by filename/summary, filter by document type and upload date, inspect extracted transactions and raw text, reprocess, or delete (with cascading cleanup).
- **Report Generation**: Downloadable **PDF** executive financial intelligence reports and **CSV** transaction exports.
- **Light & Dark Theme**: Clean fintech UI with persisted light/dark mode toggle.

---

## Project Structure

```text
d:\Intern\
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── deps.py
│   │   │   └── routes/          # auth, dashboard, documents, analysis, chat, reports
│   │   ├── core/                # config, security (JWT/bcrypt), MongoDB setup
│   │   ├── models/              # Pydantic v2 schemas
│   │   ├── services/            # file_storage, text_extractor, ai_processor, rag_service, financial_analyzer, report_generator
│   │   └── main.py
│   ├── tests/                   # Pytest API & lifecycle integration tests
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── api/                 # Axios client with JWT interceptor
│   │   ├── components/          # Layout, StatusBadge, Charts
│   │   ├── context/             # AuthContext, ThemeContext
│   │   ├── pages/               # Dashboard, Upload, Documents, DocumentDetail, Analysis, Chat, Reports, Login, Register
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── package.json
│   └── vite.config.js
└── README.md
```

---

## Setup & Running Locally

### Prerequisites
- **Python 3.11+** (tested on Python 3.14.2)
- **Node.js 20+** & **npm** (tested on Node v24.18.0)
- **MongoDB** running on `mongodb://localhost:27017`
- **Ollama** (optional for live LLM/embeddings; pull `llama3.1` and `nomic-embed-text`):
  ```bash
  ollama pull llama3.1
  ollama pull nomic-embed-text
  ```

### 1. Backend
```powershell
cd d:\Intern\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```
API docs are available at `http://127.0.0.1:8000/docs`.

### 2. Frontend
```powershell
cd d:\Intern\frontend
npm run dev
```
Open `http://localhost:5173` in your browser.

### 3. Run Tests
```powershell
cd d:\Intern\backend
.\.venv\Scripts\python.exe -m pytest -v
```

