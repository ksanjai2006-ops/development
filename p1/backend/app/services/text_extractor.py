from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional
import io

from docx import Document as DocxDocument
from PIL import Image
import pypdfium2 as pdfium
from pypdf import PdfReader


@dataclass
class ExtractedPage:
    page_number: int
    text: str
    ocr_used: bool = False


@dataclass
class ExtractionResult:
    pages: List[ExtractedPage]
    full_text: str
    page_count: int
    ocr_used: bool


_ocr_engine = None


def _get_ocr_engine():
    """Lazily initialize RapidOCR engine so startup stays fast."""
    global _ocr_engine
    if _ocr_engine is None:
        from rapidocr import RapidOCR
        _ocr_engine = RapidOCR()
    return _ocr_engine


def _run_ocr_on_image(image: Image.Image) -> str:
    """Run RapidOCR on a PIL Image and return extracted lines joined by newlines."""
    engine = _get_ocr_engine()
    if image.mode != "RGB":
        image = image.convert("RGB")
    result = engine(image)
    # RapidOCR v2+ returns an object with .txts or tuple/list depending on version
    if result is None:
        return ""
    if hasattr(result, "txts") and result.txts:
        return "\n".join(str(t) for t in result.txts if t)
    if isinstance(result, tuple) and result[0]:
        lines = [item[1] for item in result[0] if len(item) >= 2 and item[1]]
        return "\n".join(lines)
    return ""


def _extract_txt(file_path: Path) -> ExtractionResult:
    raw = file_path.read_bytes()
    text: Optional[str] = None
    for encoding in ("utf-8", "utf-8-sig", "latin-1"):
        try:
            text = raw.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        text = raw.decode("utf-8", errors="replace")
    text = text.strip()
    pages = [ExtractedPage(page_number=1, text=text, ocr_used=False)]
    return ExtractionResult(pages=pages, full_text=text, page_count=1, ocr_used=False)


def _extract_docx(file_path: Path) -> ExtractionResult:
    doc = DocxDocument(str(file_path))
    parts: List[str] = []
    for para in doc.paragraphs:
        if para.text.strip():
            parts.append(para.text.strip())
    for table in doc.tables:
        for row in table.rows:
            row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
            if row_text:
                parts.append(row_text)
    full_text = "\n".join(parts)
    pages = [ExtractedPage(page_number=1, text=full_text, ocr_used=False)]
    return ExtractionResult(pages=pages, full_text=full_text, page_count=1, ocr_used=False)


def _extract_pdf(file_path: Path) -> ExtractionResult:
    reader = PdfReader(str(file_path))
    pages: List[ExtractedPage] = []
    any_ocr = False
    pdf_doc = None

    try:
        for idx, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            used_ocr = False

            if len(text) < 30:
                # Scanned or image-only PDF page: render and run OCR
                if pdf_doc is None:
                    pdf_doc = pdfium.PdfDocument(str(file_path))
                if idx - 1 < len(pdf_doc):
                    bitmap = pdf_doc[idx - 1].render(scale=2.0)
                    pil_image = bitmap.to_pil()
                    ocr_text = _run_ocr_on_image(pil_image).strip()
                    if ocr_text:
                        text = ocr_text
                        used_ocr = True
                        any_ocr = True

            pages.append(ExtractedPage(page_number=idx, text=text, ocr_used=used_ocr))
    finally:
        if pdf_doc is not None:
            pdf_doc.close()

    full_text = "\n\n".join(f"[Page {p.page_number}]\n{p.text}" for p in pages if p.text)
    return ExtractionResult(
        pages=pages,
        full_text=full_text,
        page_count=max(len(pages), 1),
        ocr_used=any_ocr,
    )


def _extract_image(file_path: Path) -> ExtractionResult:
    with Image.open(file_path) as img:
        text = _run_ocr_on_image(img).strip()
    pages = [ExtractedPage(page_number=1, text=text, ocr_used=True)]
    return ExtractionResult(pages=pages, full_text=text, page_count=1, ocr_used=True)


def extract_document_text(file_path: str) -> ExtractionResult:
    """Extract text page-by-page from PDF, DOCX, TXT, or image files with automatic OCR."""
    path = Path(file_path)
    ext = path.suffix.lower()

    if ext == ".txt":
        return _extract_txt(path)
    if ext == ".docx":
        return _extract_docx(path)
    if ext == ".pdf":
        return _extract_pdf(path)
    if ext in {".png", ".jpg", ".jpeg", ".webp"}:
        return _extract_image(path)
    raise ValueError(f"Unsupported file extension for extraction: {ext}")

