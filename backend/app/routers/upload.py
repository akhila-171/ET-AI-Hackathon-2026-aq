from fastapi import APIRouter, File, HTTPException, UploadFile
import traceback

from app.ai.gemini_client import analyze_document
from app.ocr.pdf_parser import extract_pdf_pages
from app.services.document_service import (
    index_pdf_document,
    save_uploaded_pdf,
)

router = APIRouter(
    prefix="/upload",
    tags=["Upload"],
)


@router.post("")
@router.post("/", include_in_schema=False)
async def upload_pdf(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are currently supported.",
        )

    try:
        doc_id, safe_name, stored_path, size_bytes = save_uploaded_pdf(
            file.filename,
            file.file,
        )
        parsed = extract_pdf_pages(stored_path)
        text = parsed["full_text"] or "No readable text found in the document."

        analysis = analyze_document(text, filename=safe_name)
        record = index_pdf_document(
            doc_id=doc_id,
            filename=safe_name,
            stored_path=stored_path,
            size_bytes=size_bytes,
            analysis=analysis,
            parsed_override=parsed,
        )

        return {
            "id": record["id"],
            "filename": record["filename"],
            "size": record["size"],
            "size_bytes": record["size_bytes"],
            "pages": record["total_pages"],
            "has_text": record["has_text"],
            "summary": record["summary"],
            "equipment_mentioned": record["equipment_mentioned"],
            "maintenance_risks": record["maintenance_risks"],
            "recommended_actions": record["recommended_actions"],
            "ai_configured": record["ai_configured"],
        }
    except HTTPException:
        raise
    except Exception as exc:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(exc)) from exc