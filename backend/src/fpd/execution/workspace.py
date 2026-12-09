from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from fpd.execution.map_scene import map_scene
from fpd.execution.nominal import calculate_nominal
from fpd.execution.wind_spiral import calculate_spiral
from fpd.model.base import find_by_id, new_id
from fpd.model.map import MapScene
from fpd.model.nominal import NominalInput, NominalPreview, NominalState
from fpd.model.procedure import Chart, Procedure
from fpd.model.project import Project
from fpd.model.wind_spiral import SingleSpiralInput, SpiralPreview, SpiralState
from fpd.projects.storage import load_project, save_project
from fpd.projects.tool_points import input_points, valid_owner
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
        if not valid_owner(self.project, inputs, owner):
            raise ObjectInUseError("航图用点只能用于所属航图内的程序构造")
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
        return state

    def preview_nominal(self, inputs: NominalInput) -> NominalPreview:
        turn = calculate_nominal(self.project, "preview:turn.nominal", inputs)
        frame = LocalFrame(self.project.airport.arp)
        return NominalPreview(result=turn.result, map_track=display_track(turn, frame.description))

    def remove_nominal(self, object_id: str) -> None:
        turns = self.project.nominal_turns
        turn = find_by_id(turns, object_id)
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
        if not valid_owner(self.project, inputs, owner):
            raise ObjectInUseError("航图用点只能用于所属航图内的程序构造")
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
        uses_chart_points = any(obj.procedure_id == procedure_id and input_points(obj.inputs)
                                for obj in [*self.project.nominal_turns, *self.project.wind_spirals])
        if procedure.chart_id != chart_id and (procedure.leg_uses or procedure.point_sequence or uses_chart_points):
            raise ObjectInUseError("程序仍引用当前航图的用点或航段，请先移除引用再更换航图")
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
