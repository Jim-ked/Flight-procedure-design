from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from fpd.api.catalog import create_catalog_router
from fpd.api.chart_data import create_chart_data_router
from fpd.api.chart_points import create_chart_point_router
from fpd.api.chart_scene import create_chart_scene_router
from fpd.api.coordinates import create_coordinate_router
from fpd.api.key_positions import create_key_position_router
from fpd.api.legs import create_leg_router
from fpd.api.navaid_tolerance import create_navaid_tolerance_router
from fpd.api.nominal import create_nominal_router
from fpd.api.performance import router as performance_router
from fpd.api.project_files import create_project_file_router
from fpd.api.routes import create_router
from fpd.api.sequence import create_sequence_router
from fpd.api.tables import create_table_router
from fpd.api.toolbox import create_toolbox_router
from fpd.api.wind_spiral import create_spiral_router
from fpd.execution.chart_points import ChartPointError
from fpd.execution.workspace import ObjectInUseError, ProjectStateError, Workspace
from fpd.methods.key_positions import KeyPositionInputError
from fpd.methods.navaid_tolerance import NavaidToleranceInputError
from fpd.methods.nominal import NominalInputError
from fpd.methods.performance import PerformanceInputError
from fpd.methods.wind_spiral import SpiralInputError
from fpd.model.base import MissingObject
from fpd.model.project import Project
from fpd.model.table import TableError
from fpd.procedures.legs import InvalidLegEdit
from fpd.spatial.project_projection import ProjectionInputError


def create_app(project: Project | None = None, file_path: Path | None = None) -> FastAPI:
    app = FastAPI(title="飞行程序设计 后端开发接口")
    workspace = Workspace(project, file_path)
    app.include_router(create_router(workspace))
    app.include_router(create_catalog_router(workspace))
    app.include_router(create_chart_data_router(workspace))
    app.include_router(create_chart_scene_router(workspace))
    app.include_router(create_sequence_router(workspace))
    app.include_router(create_chart_point_router(workspace))
    app.include_router(create_leg_router(workspace))
    app.include_router(create_project_file_router(workspace))
    app.include_router(create_table_router(workspace))
    app.include_router(create_nominal_router(workspace))
    app.include_router(create_spiral_router(workspace))
    app.include_router(performance_router)
    app.include_router(create_coordinate_router(workspace))
    app.include_router(create_key_position_router(workspace))
    app.include_router(create_navaid_tolerance_router(workspace))
    app.include_router(create_toolbox_router(app))

    @app.exception_handler(PerformanceInputError)
    async def invalid_performance(request: Request, error: PerformanceInputError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={
                "detail": [{"loc": ["body", error.field], "msg": str(error)}],
            },
        )

    @app.exception_handler(MissingObject)
    async def missing_object(request: Request, error: MissingObject) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": str(error)})

    @app.exception_handler(KeyPositionInputError)
    @app.exception_handler(TableError)
    @app.exception_handler(NavaidToleranceInputError)
    @app.exception_handler(ProjectionInputError)
    @app.exception_handler(ChartPointError)
    @app.exception_handler(InvalidLegEdit)
    @app.exception_handler(NominalInputError)
    @app.exception_handler(SpiralInputError)
    async def invalid_edit(
        request: Request,
        error: (
            ChartPointError | KeyPositionInputError | InvalidLegEdit
            | NominalInputError | SpiralInputError | ProjectionInputError | NavaidToleranceInputError
        ),
    ) -> JSONResponse:
        return JSONResponse(status_code=422, content={"detail": str(error)})

    @app.exception_handler(ObjectInUseError)
    @app.exception_handler(ProjectStateError)
    async def referenced_object(
        request: Request, error: ObjectInUseError | ProjectStateError
    ) -> JSONResponse:
        return JSONResponse(status_code=409, content={"detail": str(error)})

    return app
