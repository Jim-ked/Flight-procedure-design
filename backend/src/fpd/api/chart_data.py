from fastapi import APIRouter

from fpd.execution.chart_points import edit_points
from fpd.execution.workspace import Workspace
from fpd.model.procedure import ChartDataReference, ChartPointProperties
from fpd.projects.chart_data import add_reference, chart_data_view, remove_reference


def create_chart_data_router(workspace: Workspace) -> APIRouter:
    router = APIRouter(prefix='/api/charts/{chart_id}/data')

    @router.get('')
    async def read(chart_id: str):
        return chart_data_view(workspace.project, workspace.chart(chart_id))

    @router.post('')
    async def add(chart_id: str, request: ChartDataReference):
        chart = workspace.chart(chart_id)
        add_reference(workspace.project, chart, request)
        return chart_data_view(workspace.project, chart)

    @router.delete('/{table_id}')
    async def remove(chart_id: str, table_id: str):
        chart = workspace.chart(chart_id)
        remove_reference(workspace.project, chart, table_id)
        return chart_data_view(workspace.project, chart)

    @router.post('/{table_id}/remove-records')
    async def remove_records(chart_id: str, table_id: str, ids: list[str]):
        chart = workspace.chart(chart_id)
        remove_reference(workspace.project, chart, table_id, ids)
        return chart_data_view(workspace.project, chart)

    @router.patch('/points/{point_id}')
    async def edit(chart_id: str, point_id: str, request: ChartPointProperties):
        chart = workspace.chart(chart_id)
        edit_points(chart, [point_id], request)
        return chart_data_view(workspace.project, chart)

    return router
