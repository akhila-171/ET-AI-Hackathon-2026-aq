from pathlib import Path
from typing import Any
from pypdf import PdfReader


def extract_pdf_pages(filepath: str | Path) -> dict[str, Any]:
    """Extract text page-by-page from a PDF file using PyPDF."""
    reader = PdfReader(str(filepath))
    pages: list[dict[str, Any]] = []

    for index, page in enumerate(reader.pages, start=1):
        raw_text = (page.extract_text() or "").encode("utf-8", errors="replace").decode("utf-8")
        cleaned = " ".join(raw_text.split()) if raw_text.strip() else ""
        if cleaned:
            pages.append({"page": index, "text": raw_text.strip()})

    full_text = "\n\n".join(
        f"[Page {p['page']}]\n{p['text']}" for p in pages
    )

    return {
        "total_pages": len(reader.pages),
        "pages": pages,
        "full_text": full_text,
        "has_text": bool(pages),
    }


def chunk_pages(
    pages: list[dict[str, Any]],
    chunk_size: int = 1200,
    overlap: int = 200,
) -> list[dict[str, Any]]:
    """Split page-level text into overlapping chunks while preserving page numbers."""
    chunks: list[dict[str, Any]] = []
    for entry in pages:
        page_num = entry["page"]
        text = entry["text"]
        if len(text) <= chunk_size:
            chunks.append({"page": page_num, "text": text})
            continue

        start = 0
        while start < len(text):
            end = min(len(text), start + chunk_size)
            slice_text = text[start:end].strip()
            if slice_text:
                chunks.append({"page": page_num, "text": slice_text})
            if end >= len(text):
                break
            start = max(0, end - overlap)

    return chunks
