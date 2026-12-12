from fastapi import APIRouter  # type: ignore[import]

from app.services.document_service import list_documents

router = APIRouter(
    prefix="/recommendations",
    tags=["Recommendations"],
)

DEFAULT_RECOMMENDATIONS = [
    {
        "asset": "Pump A-101",
        "priority": "High",
        "action": "Replace bearing",
        "source": "Baseline Telemetry",
    },
    {
        "asset": "Boiler B-21",
        "priority": "Medium",
        "action": "Schedule inspection",
        "source": "Baseline Telemetry",
    },
]


@router.get("")
@router.get("/", include_in_schema=False)
def recommendations():
    extracted = []
    for doc in list_documents():
        equipment = ", ".join(doc.get("equipment_mentioned") or []) or doc["filename"]
        for action in doc.get("recommended_actions") or []:
            extracted.append(
                {
                    "asset": equipment,
                    "priority": "High" if doc.get("maintenance_risks") else "Medium",
                    "action": action,
                    "source": doc["filename"],
                }
            )

    return {
        "recommendations": extracted + DEFAULT_RECOMMENDATIONS,
    }