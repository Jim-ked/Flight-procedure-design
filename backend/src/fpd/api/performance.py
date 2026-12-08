from fastapi import APIRouter

from fpd.methods.performance import calculate_tas, calculate_turn
from fpd.model.performance import TasInput, TasResult, TurnInput, TurnResult

router = APIRouter(prefix="/api/performance", tags=["performance"])


@router.post("/tas", operation_id="performance.tas")
async def tas(inputs: TasInput) -> TasResult:
    return calculate_tas(inputs)


@router.post("/turn", operation_id="performance.turn")
async def turn(inputs: TurnInput) -> TurnResult:
    return calculate_turn(inputs)
