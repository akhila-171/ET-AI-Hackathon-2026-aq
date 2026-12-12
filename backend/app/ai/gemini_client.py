import json
from typing import Any
from google import genai
from pydantic import BaseModel, Field

from app.config.settings import settings


class DocumentAnalysis(BaseModel):
    summary: str = Field(description="Concise technical summary of the industrial document.")
    equipment_mentioned: list[str] = Field(
        default_factory=list,
        description="List of equipment, machines, or components identified in the document.",
    )
    maintenance_risks: list[str] = Field(
        default_factory=list,
        description="Potential failure modes, safety hazards, or maintenance risks found.",
    )
    recommended_actions: list[str] = Field(
        default_factory=list,
        description="Concrete, actionable maintenance or inspection recommendations.",
    )


class ChatCitation(BaseModel):
    source: str = Field(description="Exact filename of the referenced document.")
    page: str = Field(description="Page reference such as 'p. 3'.")
    excerpt: str = Field(description="Short supporting quote or evidence snippet from that page.")


class GroundedChatResponse(BaseModel):
    answer: str = Field(description="Clear, technical answer grounded strictly in the provided document excerpts.")
    confidence: int = Field(ge=0, le=100, description="Confidence percentage (0-100) based on supporting evidence.")
    citations: list[ChatCitation] = Field(default_factory=list)
    recommendations: list[str] = Field(
        default_factory=list,
        description="Actionable maintenance recommendations derived from the evidence.",
    )


def is_gemini_configured() -> bool:
    key = (settings.GEMINI_API_KEY or "").strip()
    return bool(key) and key != "your_gemini_api_key_here"


def _get_client() -> genai.Client:
    if not is_gemini_configured():
        raise RuntimeError(
            "GEMINI_API_KEY is not configured in backend/.env."
        )
    return genai.Client(api_key=settings.GEMINI_API_KEY.strip())


def analyze_document(text: str, filename: str = "document.pdf") -> dict[str, Any]:
    """Analyze extracted document text using the current google-genai Interactions API."""
    if not text or not text.strip() or text.strip() == "No readable text found in the document.":
        return {
            "summary": "No readable text was found in this PDF (it may be scanned or image-only).",
            "equipment_mentioned": [],
            "maintenance_risks": [],
            "recommended_actions": ["Run OCR preprocessing on scanned pages before indexing."],
            "ai_configured": is_gemini_configured(),
        }

    if not is_gemini_configured():
        preview = text.strip()[:500]
        return {
            "summary": (
                "PDF extracted and indexed locally, but GEMINI_API_KEY is not configured in backend/.env. "
                f"Extracted preview: {preview}..."
            ),
            "equipment_mentioned": [],
            "maintenance_risks": [],
            "recommended_actions": ["Add a valid GEMINI_API_KEY to backend/.env to enable AI summaries."],
            "ai_configured": False,
        }

    client = _get_client()
    prompt = f"""Analyze the following industrial maintenance/technical document ({filename}).
Identify the key summary, equipment or components mentioned, maintenance/safety risks, and recommended maintenance actions.

Document content:
{text[:25000]}"""

    interaction = client.interactions.create(
        model=settings.GEMINI_MODEL,
        input=prompt,
        system_instruction=(
            "You are an expert industrial maintenance reliability engineer. "
            "Ground every finding strictly in the provided document text."
        ),
        response_format={
            "type": "text",
            "mime_type": "application/json",
            "schema": DocumentAnalysis.model_json_schema(),
        },
        store=False,
    )

    output = interaction.output_text or ""
    parsed = DocumentAnalysis.model_validate_json(output)
    result = parsed.model_dump()
    result["ai_configured"] = True
    return result


def generate_summary(text: str) -> str:
    """Backwards-compatible helper returning the summary text."""
    return analyze_document(text)["summary"]


def answer_from_evidence(
    question: str,
    evidence_chunks: list[dict[str, Any]],
    previous_interaction_id: str | None = None,
) -> dict[str, Any]:
    """Answer a maintenance question strictly from retrieved document page chunks."""
    if not evidence_chunks:
        return {
            "answer": (
                "No uploaded documents match your question yet. "
                "Please upload a maintenance manual, inspection report, or SOP PDF on the Documents page first."
            ),
            "confidence": 0,
            "citations": [],
            "recommendations": [],
            "interaction_id": None,
            "ai_configured": is_gemini_configured(),
        }

    if not is_gemini_configured():
        top = evidence_chunks[0]
        return {
            "answer": (
                "GEMINI_API_KEY is not configured in backend/.env, so full AI synthesis is disabled. "
                f"Most relevant excerpt found in {top['filename']} (p. {top['page']}):\n\n{top['text'][:500]}"
            ),
            "confidence": 40,
            "citations": [
                {
                    "source": c["filename"],
                    "page": f"p. {c['page']}",
                    "excerpt": c["text"][:160],
                }
                for c in evidence_chunks[:3]
            ],
            "recommendations": [
                "Add GEMINI_API_KEY to backend/.env to enable full Gemini-grounded Q&A."
            ],
            "interaction_id": None,
            "ai_configured": False,
        }

    evidence_block = "\n\n".join(
        f"[Source: {c['filename']} | Page: {c['page']}]\n{c['text']}"
        for c in evidence_chunks
    )

    prompt = f"""Answer the user's question using ONLY the provided industrial document excerpts.
Cite exact filenames and page numbers in the citations array. If the excerpts do not contain the answer, state that clearly and lower the confidence score.

Question: {question}

Document Excerpts:
{evidence_block}"""

    client = _get_client()
    kwargs: dict[str, Any] = {
        "model": settings.GEMINI_MODEL,
        "input": prompt,
        "system_instruction": (
            "You are Industrial Brain AI, an evidence-grounded maintenance assistant. "
            "Never fabricate citations, part numbers, or measurements not present in the excerpts."
        ),
        "response_format": {
            "type": "text",
            "mime_type": "application/json",
            "schema": GroundedChatResponse.model_json_schema(),
        },
    }
    if previous_interaction_id:
        kwargs["previous_interaction_id"] = previous_interaction_id

    interaction = client.interactions.create(**kwargs)
    raw = interaction.output_text or ""
    try:
        parsed = GroundedChatResponse.model_validate_json(raw)
        data = parsed.model_dump()
    except Exception:
        data = {
            "answer": raw or json.dumps(evidence_chunks[0]),
            "confidence": 75,
            "citations": [
                {
                    "source": c["filename"],
                    "page": f"p. {c['page']}",
                    "excerpt": c["text"][:140],
                }
                for c in evidence_chunks[:3]
            ],
            "recommendations": [],
        }

    data["interaction_id"] = getattr(interaction, "id", None)
    data["ai_configured"] = True
    return data