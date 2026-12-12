from fastapi import APIRouter  # type: ignore[import]

router = APIRouter(
    prefix="/analytics",
    tags=["Analytics"]
)

@router.get("/")
def analytics():

    return {
        "maintenance_trend":[22,25,19,28,31,26],
        "failure_trend":[3,4,2,6,5,3],
        "uptime":98.4,
        "maintenance_cost":18500
    }