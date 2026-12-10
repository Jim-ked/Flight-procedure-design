from fastapi import APIRouter

from fpd.execution.chart_scene import apply_coordinates, chart_scene
from fpd.model.procedure import ChartCoordinates
from fpd.spatial.chart_projection import projection_options


def create_chart_scene_router(workspace):
    router = APIRouter(prefix='/api')

    @router.get('/coordinate-systems')
    async def options():
        return projection_options(workspace.project.geographic_datum)

    @router.get('/charts/{chart_id}/scene')
    async def scene(chart_id: str):
        return chart_scene(workspace.project, workspace.chart(chart_id))

    @router.put('/charts/{chart_id}/coordinates')
    async def apply(chart_id: str, coordinates: ChartCoordinates):
        return apply_coordinates(workspace.project, workspace.chart(chart_id), coordinates)

    return router
