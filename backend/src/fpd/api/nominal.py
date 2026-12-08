from fastapi import APIRouter

from fpd.execution.workspace import Workspace
from fpd.model.nominal import NominalInput, NominalPreview, NominalState


def create_nominal_router(workspace: Workspace) -> APIRouter:
    router = APIRouter(prefix="/api/nominal-turns")

    @router.post("/preview", operation_id="turn.nominal.preview")
    async def preview(inputs: NominalInput) -> NominalPreview:
        return workspace.preview_nominal(inputs)

    @router.post("", operation_id="turn.nominal.create")
    async def create(inputs: NominalInput, procedure_id: str | None = None) -> NominalState:
        return workspace.apply_nominal(inputs, procedure_id=procedure_id)

    @router.put("/{object_id}", operation_id="turn.nominal.update")
    async def update(object_id: str, inputs: NominalInput) -> NominalState:
        return workspace.apply_nominal(inputs, object_id)

    @router.delete("/{object_id}", status_code=204, operation_id="turn.nominal.remove")
    async def remove(object_id: str) -> None:
        workspace.remove_nominal(object_id)

    return router
