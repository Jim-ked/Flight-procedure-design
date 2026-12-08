from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from fpd.execution.map_scene import map_scene, procedure_points
from fpd.execution.nominal import calculate_nominal
from fpd.execution.wind_spiral import calculate_spiral
from fpd.model.base import find_by_id, new_id
from fpd.model.data import PointUseRef, ResultPointRef
from fpd.model.map import MapScene
from fpd.model.nominal import NominalInput, NominalPreview, NominalState
from fpd.model.procedure import (
    AltitudeEvent,
    Chart,
    Constraints,
    PointUse,
    PointUseProperties,
    Procedure,
    ProcedurePath,
)
from fpd.model.project import Project
from fpd.model.wind_spiral import SingleSpiralInput, SpiralPreview, SpiralState
from fpd.procedures import paths
from fpd.projects.references import resolve_position, resolve_result_turn
from fpd.projects.storage import load_project, save_project
from fpd.spatial.local_frame import LocalFrame
from fpd.spatial.nominal_display import display_track
from fpd.spatial.spiral_display import display_spiral


class ObjectInUseError(ValueError):
    pass


class ProjectStateError(ValueError):
    pass


@dataclass
class Workspace:
    current_project: Project | None
    file_path: Path | None = None

    @property
    def project(self) -> Project:
        if self.current_project is None:
            raise ProjectStateError("请先新建或打开项目")
        return self.current_project

    def open(self, file_path: Path) -> Project:
        project = load_project(file_path)
        self.replace_project(project, file_path)
        return project

    def replace_project(self, project: Project, file_path: Path | None = None) -> MapScene:
        scene = map_scene(project)
        self.current_project = project
        self.file_path = file_path
        return scene

    def save(self, file_path: Path | None = None) -> Path:
        target = self.file_path if file_path is None else file_path
        if target is None:
            raise ProjectStateError("请先选择项目保存位置")
        save_project(self.project, target)
        self.file_path = target
        return target

    def apply_nominal(
        self, inputs: NominalInput, object_id: str | None = None, procedure_id: str | None = None
    ) -> NominalState:
        turns = self.project.nominal_turns
        previous = find_by_id(turns, object_id) if object_id is not None else None
        owner = previous.procedure_id if previous else procedure_id
        if owner is not None:
            self.procedure(owner)
        turn = calculate_nominal(self.project, object_id if previous else new_id(), inputs)
        turn.procedure_id = owner
        frame = LocalFrame(self.project.airport.arp)
        state = NominalState(object=turn, map_track=display_track(turn, frame.description))
        if previous is None:
            turns.append(turn)
        else:
            turns[turns.index(previous)] = turn
        state.procedure_points = {
            procedure.id: procedure_points(self.project, procedure)
            for procedure in self.project.procedures
            if any(
                isinstance(use.position_ref, ResultPointRef)
                and use.position_ref.object_id == turn.id
                for use in procedure.point_uses
            )
        }
        return state

    def preview_nominal(self, inputs: NominalInput) -> NominalPreview:
        turn = calculate_nominal(self.project, "preview:turn.nominal", inputs)
        frame = LocalFrame(self.project.airport.arp)
        return NominalPreview(result=turn.result, map_track=display_track(turn, frame.description))

    def remove_nominal(self, object_id: str) -> None:
        turns = self.project.nominal_turns
        turn = find_by_id(turns, object_id)
        owners = [
            procedure.name
            for procedure in self.project.procedures
            if any(
                isinstance(use.position_ref, ResultPointRef)
                and use.position_ref.object_id == object_id
                for use in procedure.point_uses
            )
        ]
        if owners:
            raise ObjectInUseError(
                f"转弯出口仍被程序用点引用：{'、'.join(owners)}；请先删除对应用点"
            )
        turns.remove(turn)

    def apply_spiral(
        self,
        inputs: SingleSpiralInput,
        object_id: str | None = None,
        procedure_id: str | None = None,
    ) -> SpiralState:
        spirals = self.project.wind_spirals
        previous = find_by_id(spirals, object_id) if object_id is not None else None
        owner = previous.procedure_id if previous else procedure_id
        if owner is not None:
            self.procedure(owner)
        spiral = calculate_spiral(self.project, object_id if previous else new_id(), inputs)
        spiral.procedure_id = owner
        frame = LocalFrame(self.project.airport.arp)
        state = SpiralState(object=spiral, map_spiral=display_spiral(spiral, frame.description))
        if previous is None:
            spirals.append(spiral)
        else:
            spirals[spirals.index(previous)] = spiral
        return state

    def remove_spiral(self, object_id: str) -> None:
        spirals = self.project.wind_spirals
        spirals.remove(find_by_id(spirals, object_id))

    def preview_spiral(self, inputs: SingleSpiralInput) -> SpiralPreview:
        spiral = calculate_spiral(self.project, "preview:wind_spiral.single", inputs)
        frame = LocalFrame(self.project.airport.arp)
        return SpiralPreview(
            result=spiral.result, map_spiral=display_spiral(spiral, frame.description)
        )

    def procedure(self, procedure_id: str) -> Procedure:
        return find_by_id(self.project.procedures, procedure_id)

    def chart(self, chart_id: str) -> Chart:
        return find_by_id(self.project.charts, chart_id)

    def add_chart(self, name: str, number: str) -> Chart:
        chart = Chart(id=new_id(), name=name, number=number)
        self.project.charts.append(chart)
        return chart

    def add_procedure(
        self, chart_id: str, name: str, kind: Literal["departure", "arrival", "approach"]
    ) -> Procedure:
        self.chart(chart_id)
        procedure = Procedure(id=new_id(), chart_id=chart_id, name=name, kind=kind)
        self.project.procedures.append(procedure)
        return procedure

    def assign_chart(self, procedure_id: str, chart_id: str) -> Procedure:
        self.chart(chart_id)
        procedure = self.procedure(procedure_id)
        if procedure.chart_id != chart_id and procedure.leg_uses:
            raise ObjectInUseError("程序仍引用当前航图的航段，请先移除这些引用再更换航图")
        procedure.chart_id = chart_id
        return procedure

    def remove_procedure(self, procedure_id: str) -> None:
        procedure = self.procedure(procedure_id)
        self.project.procedures.remove(procedure)
        self.project.nominal_turns = [
            item for item in self.project.nominal_turns if item.procedure_id != procedure_id
        ]
        self.project.wind_spirals = [
            item for item in self.project.wind_spirals if item.procedure_id != procedure_id
        ]
        self.project.map_views.pop(procedure_id, None)

    def remove_chart(self, chart_id: str) -> None:
        chart = self.chart(chart_id)
        for procedure in list(self.project.procedures):
            if procedure.chart_id == chart_id:
                self.remove_procedure(procedure.id)
        self.project.charts.remove(chart)
        self.project.map_views.pop(chart_id, None)

    def path(self, procedure_id: str, path_id: str) -> ProcedurePath:
        return find_by_id(self.procedure(procedure_id).paths, path_id)

    def add_point(
        self,
        procedure_id: str,
        path_id: str,
        position_ref: PointUseRef,
        role: str,
        constraints: Constraints,
        passing: Literal["fly_by", "fly_over"] | None = None,
        after_occurrence_id: str | None = None,
        reporting: Literal["compulsory", "on_request"] | None = None,
        annotation: str = "",
    ) -> None:
        if isinstance(position_ref, ResultPointRef):
            resolve_result_turn(self.project, position_ref, procedure_id)
        else:
            resolve_position(self.project, position_ref)
        paths.add_point(
            self.procedure(procedure_id),
            self.path(procedure_id, path_id),
            position_ref,
            role,
            constraints,
            passing,
            after_occurrence_id,
            reporting,
            annotation,
        )

    def update_point_use(
        self, procedure_id: str, point_use_id: str, properties: PointUseProperties
    ) -> PointUse:
        uses = self.procedure(procedure_id).point_uses
        previous = find_by_id(uses, point_use_id)
        updated = PointUse.model_validate(previous.model_dump() | properties.model_dump())
        uses[uses.index(previous)] = updated
        return updated

    def remove_point_use(self, procedure_id: str, point_use_id: str) -> None:
        procedure = self.procedure(procedure_id)
        use = find_by_id(procedure.point_uses, point_use_id)
        references = [
            path.name
            for path in procedure.paths
            if any(
                occurrence.anchor.kind == "point_use"
                and occurrence.anchor.point_use_id == point_use_id
                for occurrence in path.occurrences
            )
        ]
        if references:
            raise ObjectInUseError(f"用点仍被路径引用：{'、'.join(references)}；请先移除路径引用")
        procedure.point_uses.remove(use)

    def reference_point_use(
        self,
        procedure_id: str,
        path_id: str,
        point_use_id: str,
        after_occurrence_id: str | None = None,
    ) -> None:
        paths.reference_point_use(
            self.procedure(procedure_id),
            self.path(procedure_id, path_id),
            point_use_id,
            after_occurrence_id,
        )

    def add_event(
        self,
        procedure_id: str,
        path_id: str,
        event: AltitudeEvent,
        after_occurrence_id: str | None = None,
    ) -> None:
        paths.add_event(self.path(procedure_id, path_id), event, after_occurrence_id)

    def reorder(self, procedure_id: str, path_id: str, occurrence_ids: list[str]) -> None:
        paths.reorder(self.path(procedure_id, path_id), occurrence_ids)

    def remove_occurrence(self, procedure_id: str, path_id: str, occurrence_id: str) -> None:
        paths.remove_occurrence(self.path(procedure_id, path_id), occurrence_id)
