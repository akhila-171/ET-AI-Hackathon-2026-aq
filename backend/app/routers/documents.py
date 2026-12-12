from fastapi import APIRouter, HTTPException

from app.services.document_service import (
    delete_document,
    get_document,
    list_documents,
)

router = APIRouter(
    prefix="/documents",
    tags=["Documents"],
)


@router.get("")
@router.get("/", include_in_schema=False)
def get_all_documents():
    docs = list_documents()
    return {
        "documents": docs,
        "count": len(docs),
    }


@router.get("/{doc_id}")
def get_document_detail(doc_id: str):
    doc = get_document(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    return {
        k: v for k, v in doc.items() if k != "stored_path"
    }


@router.delete("/{doc_id}")
def remove_document(doc_id: str):
    if not delete_document(doc_id):
        raise HTTPException(status_code=404, detail="Document not found.")
    return {"status": "deleted", "id": doc_id}
