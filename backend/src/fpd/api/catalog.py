from typing import Annotated, Literal

from fastapi import APIRouter
from pydantic import StringConstraints

from fpd.execution.workspace import Workspace
from fpd.model.base import Model
from fpd.model.procedure import Chart, Procedure

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class Rename(Model):
    name: Name


class CreateChart(Rename):
    number: str = ""


class EditChart(Rename):
    number: str | None = None


class CreateProcedure(Rename):
    kind: Literal["departure", "arrival", "approach"]


class AssignChart(Model):
    chart_id: str


def create_catalog_router(workspace: Workspace) -> APIRouter:
    router = APIRouter(prefix="/api")

    @router.patch("/project")
    async def rename_project(request: Rename) -> Rename:
        workspace.project.name = request.name
        return request

    @router.post("/charts", status_code=201)
    async def add_chart(request: CreateChart) -> Chart:
        return workspace.add_chart(request.name, request.number.strip())

    @router.patch("/charts/{chart_id}")
    async def rename_chart(chart_id: str, request: EditChart) -> Chart:
        chart = workspace.chart(chart_id)
        chart.name = request.name
        if request.number is not None:
            chart.number = request.number.strip()
        return chart

    @router.delete("/charts/{chart_id}", status_code=204)
    async def remove_chart(chart_id: str) -> None:
        workspace.remove_chart(chart_id)

    @router.post("/charts/{chart_id}/procedures", status_code=201)
    async def add_procedure(chart_id: str, request: CreateProcedure) -> Procedure:
        return workspace.add_procedure(chart_id, request.name, request.kind)

    @router.patch("/procedures/{procedure_id}")
    async def rename_procedure(procedure_id: str, request: Rename) -> Procedure:
        procedure = workspace.procedure(procedure_id)
        procedure.name = request.name
        return procedure

    @router.put("/procedures/{procedure_id}/chart")
    async def assign_chart(procedure_id: str, request: AssignChart) -> Procedure:
        return workspace.assign_chart(procedure_id, request.chart_id)

    @router.delete("/procedures/{procedure_id}", status_code=204)
    async def remove_procedure(procedure_id: str) -> None:
        workspace.remove_procedure(procedure_id)

    return router
