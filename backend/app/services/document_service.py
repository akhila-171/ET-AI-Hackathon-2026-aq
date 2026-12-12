from datetime import datetime, timezone
import json
from pathlib import Path
import re
import shutil
from typing import Any, BinaryIO
import uuid

from app.config.settings import settings
from app.ocr.pdf_parser import chunk_pages, extract_pdf_pages

PDF_DIR = settings.UPLOAD_DIR / "pdfs"
PROCESSED_DIR = settings.UPLOAD_DIR / "processed"
INDEX_PATH = PROCESSED_DIR / "documents_index.json"

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "are", "was", "were",
    "what", "when", "where", "which", "who", "how", "why", "about", "into",
    "have", "has", "had", "does", "did", "can", "could", "should", "would",
    "will", "all", "any", "not", "but", "you", "your", "our", "their",
}


def _ensure_dirs() -> None:
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


def _load_index() -> list[dict[str, Any]]:
    _ensure_dirs()
    if not INDEX_PATH.exists():
        return []
    try:
        return json.loads(INDEX_PATH.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []


def _save_index(records: list[dict[str, Any]]) -> None:
    _ensure_dirs()
    INDEX_PATH.write_text(
        json.dumps(records, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def sanitize_filename(filename: str | None) -> str:
    base = Path(filename or "document.pdf").name
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", base).strip("._")
    return cleaned or "document.pdf"


def save_uploaded_pdf(filename: str | None, file_obj: BinaryIO) -> tuple[str, str, Path, int]:
    _ensure_dirs()
    doc_id = str(uuid.uuid4())
    safe_name = sanitize_filename(filename)
    stored_path = PDF_DIR / f"{doc_id[:8]}_{safe_name}"

    with stored_path.open("wb") as buffer:
        shutil.copyfileobj(file_obj, buffer)

    size_bytes = stored_path.stat().st_size
    return doc_id, safe_name, stored_path, size_bytes


def format_size(size_bytes: int) -> str:
    if size_bytes < 1024:
        return f"{size_bytes} B"
    if size_bytes < 1024 * 1024:
        return f"{round(size_bytes / 1024)} KB"
    return f"{size_bytes / (1024 * 1024):.1f} MB"


def index_pdf_document(
    doc_id: str,
    filename: str,
    stored_path: Path,
    size_bytes: int,
    analysis: dict[str, Any],
    parsed_override: dict[str, Any] | None = None,
) -> dict[str, Any]:
    parsed = parsed_override or extract_pdf_pages(stored_path)
    chunks = chunk_pages(parsed["pages"])

    record = {
        "id": doc_id,
        "filename": filename,
        "stored_path": str(stored_path),
        "size_bytes": size_bytes,
        "size": format_size(size_bytes),
        "type": "PDF",
        "total_pages": parsed["total_pages"],
        "has_text": parsed["has_text"],
        "uploaded_at": datetime.now(timezone.utc).isoformat(),
        "summary": analysis.get("summary", ""),
        "equipment_mentioned": analysis.get("equipment_mentioned", []),
        "maintenance_risks": analysis.get("maintenance_risks", []),
        "recommended_actions": analysis.get("recommended_actions", []),
        "ai_configured": analysis.get("ai_configured", False),
        "chunks": chunks,
    }

    records = _load_index()
    records.insert(0, record)
    _save_index(records)
    return record


def list_documents() -> list[dict[str, Any]]:
    records = _load_index()
    return [
        {
            "id": r["id"],
            "filename": r["filename"],
            "size": r.get("size", format_size(r.get("size_bytes", 0))),
            "size_bytes": r.get("size_bytes", 0),
            "type": r.get("type", "PDF"),
            "total_pages": r.get("total_pages", 0),
            "has_text": r.get("has_text", True),
            "uploaded_at": r.get("uploaded_at", ""),
            "summary": r.get("summary", ""),
            "equipment_mentioned": r.get("equipment_mentioned", []),
            "maintenance_risks": r.get("maintenance_risks", []),
            "recommended_actions": r.get("recommended_actions", []),
            "ai_configured": r.get("ai_configured", False),
        }
        for r in records
    ]


def get_document(doc_id: str) -> dict[str, Any] | None:
    for r in _load_index():
        if r["id"] == doc_id:
            return r
    return None


def delete_document(doc_id: str) -> bool:
    records = _load_index()
    remaining = []
    removed = None
    for r in records:
        if r["id"] == doc_id:
            removed = r
        else:
            remaining.append(r)

    if removed is None:
        return False

    _save_index(remaining)
    stored = Path(removed.get("stored_path", ""))
    if stored.is_file():
        stored.unlink(missing_ok=True)
    return True


def _tokenize(text: str) -> list[str]:
    return [
        t for t in re.findall(r"[a-z0-9]+", text.lower())
        if len(t) > 1 and t not in STOPWORDS
    ]


def retrieve_relevant_chunks(
    question: str,
    document_id: str | None = None,
    top_k: int = 6,
) -> list[dict[str, Any]]:
    records = _load_index()
    if document_id:
        records = [r for r in records if r["id"] == document_id]

    if not records:
        return []

    query_tokens = _tokenize(question)
    q_lower = question.lower().strip()
    scored: list[tuple[float, dict[str, Any]]] = []

    for rec in records:
        filename = rec["filename"]
        fname_tokens = set(_tokenize(filename))
        for chunk in rec.get("chunks", []):
            text = chunk["text"]
            text_lower = text.lower()
            c_tokens = _tokenize(text)
            if not c_tokens:
                continue

            overlap = sum(1 for qt in set(query_tokens) if qt in c_tokens or qt in fname_tokens)
            freq_bonus = sum(min(c_tokens.count(qt), 3) * 0.25 for qt in set(query_tokens))
            phrase_bonus = 2.0 if q_lower and len(q_lower) >= 6 and q_lower in text_lower else 0.0
            score = overlap * 2.0 + freq_bonus + phrase_bonus

            scored.append((
                score,
                {
                    "document_id": rec["id"],
                    "filename": filename,
                    "page": chunk["page"],
                    "text": text,
                    "score": round(score, 2),
                },
            ))

    scored.sort(key=lambda item: item[0], reverse=True)
    positive = [item[1] for item in scored if item[0] > 0]
    if positive:
        return positive[:top_k]

    # Fallback: return leading chunks from the newest matching document for broad summary questions.
    return [item[1] for item in scored[:top_k]]
