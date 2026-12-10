from fastapi import APIRouter

from fpd.api.requests import OpenProject, SaveProject
from fpd.execution.map_scene import map_scene
from fpd.execution.workspace import Workspace
from fpd.model.data import Datasets
from fpd.model.map import MapScene
from fpd.model.map_view import MapViewSettings
from fpd.model.project import Project


def create_router(workspace: Workspace) -> APIRouter:
    router = APIRouter(prefix="/api")

    @router.get("/project")
    async def get_project() -> Project | None:
        return workspace.current_project

    @router.get("/project/business-data")
    async def get_business_data() -> Datasets:
        return workspace.project.datasets

    @router.get("/map")
    async def get_map() -> MapScene:
        return map_scene(workspace.project)

    @router.post("/project/open")
    async def open_project(request: OpenProject) -> Project:
        return workspace.open(request.path)

    @router.post("/project/save")
    async def save_project(request: SaveProject) -> dict[str, str]:
        return {"path": str(workspace.save(request.path))}

    @router.put("/project/map-views")
    async def set_map_views(views: dict[str, MapViewSettings]) -> dict[str, MapViewSettings]:
        for view_id in views:
            if view_id != "project" and not any(chart.id == view_id for chart in workspace.project.charts):
                workspace.procedure(view_id)
        workspace.project.map_views = views
        return views

    return router
