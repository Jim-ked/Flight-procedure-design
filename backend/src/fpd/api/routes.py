from fastapi import APIRouter

from fpd.api.requests import (
    AddEvent,
    AddPoint,
    OpenProject,
    ReferencePointUse,
    ReorderPath,
    SaveProject,
)
from fpd.execution.map_scene import map_scene, procedure_points
from fpd.execution.workspace import Workspace
from fpd.model.base import Model
from fpd.model.map import MapScene, MapUsePoint
from fpd.model.map_view import MapViewSettings
from fpd.model.procedure import PointUse, PointUseProperties, ProcedurePath, SegmentRef, UseAnchor
from fpd.model.project import Project
from fpd.procedures.paths import segments


class PathState(Model):
    path: ProcedurePath
    point_uses: list[PointUse]
    map_points: list[MapUsePoint]


class PointUseState(Model):
    point_use: PointUse
    map_points: list[MapUsePoint]


def create_router(workspace: Workspace) -> APIRouter:
    router = APIRouter(prefix="/api")

    def path_state(procedure_id: str, path_id: str) -> PathState:
        path = workspace.path(procedure_id, path_id)
        used_ids = {
            occurrence.anchor.point_use_id
            for occurrence in path.occurrences
            if isinstance(occurrence.anchor, UseAnchor)
        }
        return PathState(
            path=path,
            map_points=procedure_points(workspace.project, workspace.procedure(procedure_id)),
            point_uses=[
                use for use in workspace.procedure(procedure_id).point_uses if use.id in used_ids
            ],
        )

    @router.get("/project")
    async def get_project() -> Project | None:
        return workspace.current_project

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

    @router.get("/procedures/{procedure_id}/paths/{path_id}")
    async def get_path(procedure_id: str, path_id: str) -> PathState:
        return path_state(procedure_id, path_id)

    @router.put("/procedures/{procedure_id}/point-uses/{point_use_id}")
    async def update_point_use(
        procedure_id: str, point_use_id: str, request: PointUseProperties
    ) -> PointUseState:
        use = workspace.update_point_use(procedure_id, point_use_id, request)
        return PointUseState(
            point_use=use,
            map_points=procedure_points(workspace.project, workspace.procedure(procedure_id)),
        )

    @router.delete("/procedures/{procedure_id}/point-uses/{point_use_id}", status_code=204)
    async def remove_point_use(procedure_id: str, point_use_id: str) -> None:
        workspace.remove_point_use(procedure_id, point_use_id)

    @router.get("/procedures/{procedure_id}/paths/{path_id}/segments")
    async def get_segments(procedure_id: str, path_id: str) -> list[SegmentRef]:
        return segments(workspace.path(procedure_id, path_id))

    @router.post("/procedures/{procedure_id}/paths/{path_id}/occurrences")
    async def add_point(
        procedure_id: str, path_id: str, request: AddPoint | ReferencePointUse | AddEvent
    ) -> PathState:
        if isinstance(request, ReferencePointUse):
            workspace.reference_point_use(
                procedure_id, path_id, request.point_use_id, request.after_occurrence_id
            )
        elif isinstance(request, AddPoint):
            workspace.add_point(
                procedure_id,
                path_id,
                request.position_ref,
                request.use.role,
                request.use.constraints,
                request.use.passing,
                request.after_occurrence_id,
                request.use.reporting,
                request.use.annotation,
            )
        else:
            workspace.add_event(procedure_id, path_id, request.event, request.after_occurrence_id)
        return path_state(procedure_id, path_id)

    @router.patch("/procedures/{procedure_id}/paths/{path_id}")
    async def reorder_path(procedure_id: str, path_id: str, request: ReorderPath) -> PathState:
        workspace.reorder(procedure_id, path_id, request.occurrence_ids)
        return path_state(procedure_id, path_id)

    @router.delete("/procedures/{procedure_id}/paths/{path_id}/occurrences/{occurrence_id}")
    async def remove_occurrence(procedure_id: str, path_id: str, occurrence_id: str) -> PathState:
        workspace.remove_occurrence(procedure_id, path_id, occurrence_id)
        return path_state(procedure_id, path_id)

    return router
