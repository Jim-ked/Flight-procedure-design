from fastapi import APIRouter

from fpd.methods.performance import calculate_tas, calculate_turn
from fpd.model.performance import TasInput, TasResult, TurnInput, TurnResult

router = APIRouter(prefix="/api/performance", tags=["performance"])


@router.post("/tas")
async def tas(inputs: TasInput) -> TasResult:
    return calculate_tas(inputs)


@router.post("/turn")
async def turn(inputs: TurnInput) -> TurnResult:
    return calculate_turn(inputs)
