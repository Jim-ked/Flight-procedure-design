from fastapi import APIRouter

from fpd.execution.navaid_tolerance import preview_vor_angular
from fpd.execution.workspace import Workspace
from fpd.model.navaid_tolerance import VorAngularInput, VorAngularPreview


def create_navaid_tolerance_router(workspace: Workspace) -> APIRouter:
    router = APIRouter(prefix="/api/navaid-tolerances", tags=["navaid-tolerances"])

    @router.post("/vor-angular/preview", operation_id="tolerance.vor_angular.preview")
    async def vor_angular(inputs: VorAngularInput) -> VorAngularPreview:
        return preview_vor_angular(workspace.project, inputs)

    return router
