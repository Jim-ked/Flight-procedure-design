from fpd.model.base import find_by_id, new_id
from fpd.model.procedure import Chart, FlightLeg, LegUse, Procedure
from fpd.model.project import Project


class InvalidLegEdit(ValueError):
    pass


def chart_for(project: Project, procedure: Procedure) -> Chart:
    if procedure.chart_id is None:
        raise InvalidLegEdit("请先将程序归入航图")
    return find_by_id(project.charts, procedure.chart_id)


def add_leg(chart: Chart, name: str) -> FlightLeg:
    leg = FlightLeg(id=new_id(), name=name)
    chart.legs.append(leg)
    return leg


def users(project: Project, chart: Chart, leg_id: str) -> list[Procedure]:
    find_by_id(chart.legs, leg_id)
    return [procedure for procedure in project.procedures
            if procedure.chart_id == chart.id
            and any(use.leg_id == leg_id for use in procedure.leg_uses)]


def append_use(project: Project, procedure: Procedure, leg_id: str) -> LegUse:
    find_by_id(chart_for(project, procedure).legs, leg_id)
    use = LegUse(id=new_id(), leg_id=leg_id)
    procedure.leg_uses.append(use)
    return use


def reorder(procedure: Procedure, use_ids: list[str]) -> None:
    current = {use.id: use for use in procedure.leg_uses}
    if len(use_ids) != len(current) or set(use_ids) != set(current):
        raise InvalidLegEdit("新顺序必须恰好包含每条航段使用记录，不能遗漏或重复")
    procedure.leg_uses = [current[use_id] for use_id in use_ids]


def make_independent(
    project: Project, procedure: Procedure, use_id: str, name: str
) -> FlightLeg:
    use = find_by_id(procedure.leg_uses, use_id)
    chart = chart_for(project, procedure)
    source = find_by_id(chart.legs, use.leg_id)
    copy = source.model_copy(deep=True, update={"id": new_id(), "name": name})
    chart.legs.append(copy)
    use.leg_id = copy.id
    return copy
