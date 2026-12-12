from typing import Any

from app.ai.gemini_client import answer_from_evidence
from app.services.document_service import retrieve_relevant_chunks


def ask_documents(
    question: str,
    document_id: str | None = None,
    previous_interaction_id: str | None = None,
) -> dict[str, Any]:
    chunks = retrieve_relevant_chunks(
        question=question,
        document_id=document_id,
        top_k=6,
    )
    return answer_from_evidence(
        question=question,
        evidence_chunks=chunks,
        previous_interaction_id=previous_interaction_id,
    )
