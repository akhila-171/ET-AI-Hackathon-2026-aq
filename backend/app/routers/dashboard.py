from fastapi import APIRouter  # type: ignore[import]

router = APIRouter(
    prefix="/dashboard",
    tags=["Dashboard"]
)

@router.get("/")
def get_dashboard():

    return {
        "total_assets": 128,
        "documents": 46,
        "active_incidents": 3,
        "pending_maintenance": 11,
        "compliance_score": 94,
        "asset_health": 96
    }
