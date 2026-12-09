from fastapi import APIRouter

from fpd.execution.navaid_tolerance import preview_vor_angular
from fpd.execution.workspace import Workspace
from fpd.model.navaid_tolerance import VorAngularInput, VorAngularPreview, VorAngularState


def create_navaid_tolerance_router(workspace: Workspace) -> APIRouter:
    router = APIRouter(prefix="/api/navaid-tolerances", tags=["navaid-tolerances"])

    @router.post("/vor-angular/preview", operation_id="tolerance.vor_angular.preview")
    async def vor_angular(inputs: VorAngularInput) -> VorAngularPreview:
        return preview_vor_angular(workspace.project, inputs)

    @router.post("/vor-angular", operation_id="tolerance.vor_angular.create")
    async def create(inputs: VorAngularInput, chart_id: str | None = None) -> VorAngularState:
        return workspace.apply_vor(inputs, chart_id=chart_id)

    @router.put("/vor-angular/{object_id}", operation_id="tolerance.vor_angular.update")
    async def update(object_id: str, inputs: VorAngularInput) -> VorAngularState:
        return workspace.apply_vor(inputs, object_id)

    @router.delete("/vor-angular/{object_id}", status_code=204, operation_id="tolerance.vor_angular.remove")
    async def remove(object_id: str) -> None:
        workspace.remove_vor(object_id)

    return router
