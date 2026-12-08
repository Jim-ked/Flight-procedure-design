from fastapi import APIRouter

from fpd.execution.workspace import Workspace
from fpd.model.nominal import NominalInput, NominalState


def create_nominal_router(workspace: Workspace) -> APIRouter:
    router = APIRouter(prefix="/api/nominal-turns")

    @router.post("")
    async def create(inputs: NominalInput, procedure_id: str | None = None) -> NominalState:
        return workspace.apply_nominal(inputs, procedure_id=procedure_id)

    @router.put("/{object_id}")
    async def update(object_id: str, inputs: NominalInput) -> NominalState:
        return workspace.apply_nominal(inputs, object_id)

    @router.delete("/{object_id}", status_code=204)
    async def remove(object_id: str) -> None:
        workspace.remove_nominal(object_id)

    return router
