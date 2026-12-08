from fastapi import APIRouter

from fpd.api.catalog import Name, Rename
from fpd.execution.legs import create_leg, edit_leg, leg_geometry
from fpd.execution.workspace import ObjectInUseError, Workspace
from fpd.model.base import Model, find_by_id
from fpd.model.leg import GeodesicLegDefinition
from fpd.model.map import LegGeometry
from fpd.model.procedure import FlightLeg, LegUse
from fpd.procedures import legs


class CreateLeg(Model):
    name: Name = ""
    definition: GeodesicLegDefinition | None = None


class EditLeg(Model):
    name: Name | None = None
    definition: GeodesicLegDefinition


class CopyLeg(Model):
    name: Name | None = None


class ReferenceLeg(Model):
    leg_id: str


class ReorderLegs(Model):
    use_ids: list[str]


class LegUser(Model):
    procedure_id: str
    name: str


class LegState(Model):
    leg: FlightLeg
    users: list[LegUser]
    geometry: LegGeometry | None = None


class CreatedLegState(LegState):
    use: LegUse


def create_leg_router(workspace: Workspace) -> APIRouter:
    router = APIRouter(prefix="/api")

    def state(chart_id: str, leg_id: str) -> LegState:
        chart = workspace.chart(chart_id)
        leg = find_by_id(chart.legs, leg_id)
        return LegState(
            leg=leg,
            geometry=leg_geometry(workspace.project, chart_id, leg.id, leg.name, leg.definition)
            if leg.definition is not None else None,
            users=[LegUser(procedure_id=p.id, name=p.name)
                   for p in legs.users(workspace.project, chart, leg_id)],
        )

    @router.get("/charts/{chart_id}/legs")
    async def list_legs(chart_id: str) -> list[LegState]:
        return [state(chart_id, leg.id) for leg in workspace.chart(chart_id).legs]

    @router.post("/charts/{chart_id}/legs", status_code=201)
    async def add_leg(chart_id: str, request: CreateLeg) -> LegState:
        leg = create_leg(workspace.project, workspace.chart(chart_id), request.name, request.definition)
        return state(chart_id, leg.id)

    @router.post("/procedures/{procedure_id}/legs", status_code=201)
    async def create_for_procedure(procedure_id: str, request: CreateLeg) -> CreatedLegState:
        procedure = workspace.procedure(procedure_id)
        chart = legs.chart_for(workspace.project, procedure)
        leg = create_leg(workspace.project, chart, request.name, request.definition)
        use = legs.append_use(workspace.project, procedure, leg.id)
        return CreatedLegState(**state(chart.id, leg.id).model_dump(), use=use)

    @router.put("/charts/{chart_id}/legs/{leg_id}")
    async def update_leg(chart_id: str, leg_id: str, request: EditLeg) -> LegState:
        leg = find_by_id(workspace.chart(chart_id).legs, leg_id)
        edit_leg(workspace.project, chart_id, leg, request.name, request.definition)
        return state(chart_id, leg_id)

    @router.patch("/charts/{chart_id}/legs/{leg_id}")
    async def rename_leg(chart_id: str, leg_id: str, request: Rename) -> LegState:
        find_by_id(workspace.chart(chart_id).legs, leg_id).name = request.name
        return state(chart_id, leg_id)

    @router.put("/charts/{chart_id}/legs/{leg_id}/definition")
    async def define_leg(
        chart_id: str, leg_id: str, request: GeodesicLegDefinition
    ) -> LegState:
        leg = find_by_id(workspace.chart(chart_id).legs, leg_id)
        leg_geometry(workspace.project, chart_id, leg.id, leg.name, request)
        leg.definition = request
        return state(chart_id, leg_id)

    @router.delete("/charts/{chart_id}/legs/{leg_id}/definition", status_code=204)
    async def clear_definition(chart_id: str, leg_id: str) -> None:
        find_by_id(workspace.chart(chart_id).legs, leg_id).definition = None

    @router.delete("/charts/{chart_id}/legs/{leg_id}", status_code=204)
    async def remove_leg(chart_id: str, leg_id: str) -> None:
        chart = workspace.chart(chart_id)
        owners = legs.users(workspace.project, chart, leg_id)
        if owners:
            raise ObjectInUseError("航段仍被程序引用：" + "、".join(p.name for p in owners))
        chart.legs.remove(find_by_id(chart.legs, leg_id))

    @router.post("/procedures/{procedure_id}/leg-uses", status_code=201)
    async def reference_leg(procedure_id: str, request: ReferenceLeg) -> LegUse:
        return legs.append_use(
            workspace.project, workspace.procedure(procedure_id), request.leg_id
        )

    @router.put("/procedures/{procedure_id}/leg-uses/order")
    async def reorder_legs(procedure_id: str, request: ReorderLegs) -> list[LegUse]:
        procedure = workspace.procedure(procedure_id)
        legs.reorder(procedure, request.use_ids)
        return procedure.leg_uses

    @router.delete("/procedures/{procedure_id}/leg-uses/{use_id}", status_code=204)
    async def remove_use(procedure_id: str, use_id: str) -> None:
        uses = workspace.procedure(procedure_id).leg_uses
        uses.remove(find_by_id(uses, use_id))

    @router.post("/procedures/{procedure_id}/leg-uses/{use_id}/independent", status_code=201)
    async def make_independent(procedure_id: str, use_id: str, request: CopyLeg) -> LegState:
        procedure = workspace.procedure(procedure_id)
        leg = legs.make_independent(workspace.project, procedure, use_id, request.name)
        return state(procedure.chart_id, leg.id)

    return router
