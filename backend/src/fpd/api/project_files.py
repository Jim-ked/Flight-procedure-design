from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Response
from pydantic import Field, StringConstraints

from fpd.execution.workspace import Workspace
from fpd.model.base import Model
from fpd.model.map import MapScene
from fpd.model.project import Project
from fpd.projects.creation import create_project

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class NewProject(Model):
    name: Name
    airport_name: Name
    icao: Name
    latitude_deg: float = Field(ge=-90, le=90)
    longitude_deg: float = Field(ge=-180, le=180)


class ProjectState(Model):
    project: Project
    scene: MapScene


def create_project_file_router(workspace: Workspace) -> APIRouter:
    router = APIRouter(prefix="/api/project")

    def activate(project: Project) -> ProjectState:
        scene = workspace.replace_project(project)
        return ProjectState(project=project, scene=scene)

    @router.get("/location")
    async def location() -> dict[str, Path | None]:
        return {"path": workspace.file_path}

    @router.post("/new", status_code=201)
    async def new_project(request: NewProject) -> ProjectState:
        return activate(create_project(**request.model_dump()))

    @router.post("/load")
    async def load_project_file(project: Project) -> ProjectState:
        return activate(project)

    @router.get("/file")
    async def project_file() -> Response:
        return Response(workspace.project.model_dump_json(indent=2) + "\n",
                        media_type="application/json")

    @router.post("/browser-file", status_code=204)
    async def use_browser_file() -> None:
        workspace.project
        workspace.file_path = None

    return router
