from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from fpd.api.routes import create_router
from fpd.execution.workspace import Workspace
from fpd.model.base import MissingObject
from fpd.model.project import Project
from fpd.procedures.paths import InvalidPathEdit


def create_app(project: Project, file_path: Path) -> FastAPI:
    app = FastAPI(title="飞行程序设计 后端开发接口")
    app.include_router(create_router(Workspace(project, file_path)))

    @app.exception_handler(MissingObject)
    async def missing_object(request: Request, error: MissingObject) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": str(error)})

    @app.exception_handler(InvalidPathEdit)
    async def invalid_edit(request: Request, error: InvalidPathEdit) -> JSONResponse:
        return JSONResponse(status_code=422, content={"detail": str(error)})

    return app
