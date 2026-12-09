from fastapi import APIRouter

from fpd.execution.key_positions import preview_departure_tp
from fpd.execution.workspace import Workspace
from fpd.model.key_positions import DepartureTPInput, DepartureTPPreview


def create_key_position_router(workspace: Workspace) -> APIRouter:
    router = APIRouter(prefix="/api/key-positions", tags=["key-positions"])

    @router.get("/departure-tp/defaults")
    async def departure_tp_defaults() -> dict[str, float]:
        return {"pdg_percent": DepartureTPInput.model_fields["pdg_percent"].default}

    @router.post("/departure-tp/preview", operation_id="position.departure_tp.preview")
    async def departure_tp(inputs: DepartureTPInput) -> DepartureTPPreview:
        return preview_departure_tp(workspace.project, inputs)

    return router
