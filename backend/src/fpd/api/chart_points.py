from fastapi import APIRouter
from pydantic import Field

from fpd.execution.chart_points import (
    adopt_positions,
    apply_departure_tp,
    edit_points,
    point_state,
    remove_point,
)
from fpd.execution.navaid_tolerance import vor_label
from fpd.execution.workspace import ObjectInUseError, Workspace
from fpd.model.base import Model
from fpd.model.data import ChartSourceRef
from fpd.model.key_positions import DepartureTPInput
from fpd.model.procedure import ChartPointProperties, ChartPointState
from fpd.projects.tool_points import point_users


class AdoptPositions(Model):
    position_refs: list[ChartSourceRef] = Field(min_length=1)


class EditPoints(Model):
    point_ids: list[str] = Field(min_length=1)
    changes: ChartPointProperties


def create_chart_point_router(workspace: Workspace) -> APIRouter:
    router = APIRouter(prefix="/api/charts/{chart_id}", tags=["chart-points"])

    @router.get("/points")
    async def list_points(chart_id: str) -> list[ChartPointState]:
        chart = workspace.chart(chart_id)
        return [point_state(workspace.project, chart, point) for point in chart.points]

    @router.post("/points/adopt")
    async def adopt(chart_id: str, request: AdoptPositions) -> list[ChartPointState]:
        return adopt_positions(workspace.project, workspace.chart(chart_id), request.position_refs)

    @router.patch("/points")
    async def edit(chart_id: str, request: EditPoints) -> list[ChartPointState]:
        chart = workspace.chart(chart_id)
        points = edit_points(chart, request.point_ids, request.changes)
        return [point_state(workspace.project, chart, point) for point in points]

    @router.delete("/points/{point_id}", status_code=204)
    async def remove(chart_id: str, point_id: str) -> None:
        users = [p.name for p in workspace.project.procedures if p.chart_id == chart_id
                 and any(item.chart_point_id == point_id for item in p.point_sequence)]
        users.extend(vor_label(workspace.project, obj) if obj.method_id == "tolerance.vor_angular" else obj.inputs.name
                     for obj in point_users(workspace.project, chart_id, point_id))
        if users:
            raise ObjectInUseError(f"用点仍被程序或构造引用：{'、'.join(users)}；请先移除相关引用")
        remove_point(workspace.chart(chart_id), point_id)

    @router.post("/departure-tps", status_code=201, operation_id="position.departure_tp.create")
    async def create_tp(chart_id: str, inputs: DepartureTPInput) -> ChartPointState:
        return apply_departure_tp(workspace.project, workspace.chart(chart_id), inputs)

    @router.put("/departure-tps/{point_id}", operation_id="position.departure_tp.update")
    async def update_tp(chart_id: str, point_id: str, inputs: DepartureTPInput) -> ChartPointState:
        return apply_departure_tp(workspace.project, workspace.chart(chart_id), inputs, point_id)

    return router
