from fpd.model.base import find_by_id
from fpd.model.data import ChartPointInput
from fpd.model.navaid_tolerance import VorAngularInput
from fpd.model.nominal import NominalInput
from fpd.model.project import Project
from fpd.model.wind_spiral import SingleSpiralInput


def input_points(inputs: NominalInput | SingleSpiralInput | VorAngularInput) -> list[ChartPointInput]:
    if isinstance(inputs, NominalInput):
        refs = [inputs.start, inputs.turn_point]
        if inputs.end.kind == "exit_point":
            refs.append(inputs.end.exit_point)
    elif isinstance(inputs, SingleSpiralInput):
        refs = [inputs.start, inputs.direction_point]
    else:
        refs = [inputs.target]
    return [ref for ref in refs if isinstance(ref, ChartPointInput)]


def point_users(project: Project, chart_id: str, point_id: str):
    return [obj for obj in [*project.nominal_turns, *project.wind_spirals, *project.vor_tolerances]
            if any(ref.chart_id == chart_id and ref.point_id == point_id
                   for ref in input_points(obj.inputs))]


def valid_owner(project: Project, inputs, procedure_id: str | None) -> bool:
    refs = input_points(inputs)
    if not refs:
        return True
    if procedure_id is None:
        return False
    owner = find_by_id(project.procedures, procedure_id)
    return all(ref.chart_id == owner.chart_id for ref in refs)
