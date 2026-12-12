from fastapi import APIRouter  # type: ignore[import]

router=APIRouter(
    prefix="/compliance",
    tags=["Compliance"]
)

@router.get("/")
def compliance():

    return {

        "score":94,

        "pending_inspections":4,

        "expired_permits":1,

        "alerts":[

            "Safety inspection due",

            "Fire audit pending",

            "PPE audit overdue"

        ]

    }