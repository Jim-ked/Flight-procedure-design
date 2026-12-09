from fastapi import APIRouter
from pydantic import Field

from fpd.execution.chart_points import point_state
from fpd.execution.workspace import ObjectInUseError, Workspace
from fpd.model.base import Model, find_by_id, new_id
from fpd.model.procedure import ChartPointState, PointOccurrence


class AppendPoints(Model):
    point_ids: list[str] = Field(min_length=1)


class ReorderPoints(Model):
    occurrence_ids: list[str]


class SequenceRow(Model):
    occurrence: PointOccurrence
    location: ChartPointState


def create_sequence_router(workspace: Workspace) -> APIRouter:
    router = APIRouter(prefix="/api/procedures/{procedure_id}/point-sequence")

    def rows(procedure_id: str) -> list[SequenceRow]:
        procedure = workspace.procedure(procedure_id)
        chart = workspace.chart(procedure.chart_id)
        return [SequenceRow(occurrence=item, location=point_state(
            workspace.project, chart, find_by_id(chart.points, item.chart_point_id),
        )) for item in procedure.point_sequence]

    @router.get("")
    async def get(procedure_id: str) -> list[SequenceRow]:
        return rows(procedure_id)

    @router.post("")
    async def append(procedure_id: str, request: AppendPoints) -> list[SequenceRow]:
        procedure = workspace.procedure(procedure_id)
        chart = workspace.chart(procedure.chart_id)
        points = [find_by_id(chart.points, point_id) for point_id in request.point_ids]
        procedure.point_sequence.extend(PointOccurrence(id=new_id(), chart_point_id=p.id) for p in points)
        return rows(procedure_id)

    @router.put("")
    async def reorder(procedure_id: str, request: ReorderPoints) -> list[SequenceRow]:
        procedure = workspace.procedure(procedure_id)
        current = {item.id: item for item in procedure.point_sequence}
        if len(request.occurrence_ids) != len(current) or set(request.occurrence_ids) != set(current):
            raise ObjectInUseError("排序必须包含当前每一次经过，且不能重复")
        procedure.point_sequence = [current[key] for key in request.occurrence_ids]
        return rows(procedure_id)

    @router.delete("/{occurrence_id}")
    async def remove(procedure_id: str, occurrence_id: str) -> list[SequenceRow]:
        items = workspace.procedure(procedure_id).point_sequence
        items.remove(find_by_id(items, occurrence_id))
        return rows(procedure_id)

    return router
