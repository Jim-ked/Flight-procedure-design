from fastapi import APIRouter

from fpd.execution.workspace import Workspace
from fpd.model.wind_spiral import SingleSpiralInput, SpiralPreview, SpiralState


def create_spiral_router(workspace: Workspace) -> APIRouter:
    router = APIRouter(prefix="/api/wind-spirals")

    @router.post("/preview", operation_id="wind_spiral.single.preview")
    async def preview(inputs: SingleSpiralInput) -> SpiralPreview:
        return workspace.preview_spiral(inputs)

    @router.post("", operation_id="wind_spiral.single.create")
    async def create(inputs: SingleSpiralInput, procedure_id: str | None = None) -> SpiralState:
        return workspace.apply_spiral(inputs, procedure_id=procedure_id)

    @router.put("/{object_id}", operation_id="wind_spiral.single.update")
    async def update(object_id: str, inputs: SingleSpiralInput) -> SpiralState:
        return workspace.apply_spiral(inputs, object_id)

    @router.delete("/{object_id}", status_code=204, operation_id="wind_spiral.single.remove")
    async def remove(object_id: str) -> None:
        workspace.remove_spiral(object_id)

    return router
