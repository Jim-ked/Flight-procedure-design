from fpd.execution.key_positions import preview_departure_tp
from fpd.model.base import find_by_id, new_id
from fpd.model.coordinates import GeographicPoint
from fpd.model.data import ChartSourceRef, DepartureTPRef
from fpd.model.key_positions import DepartureTP, DepartureTPInput
from fpd.model.procedure import Chart, ChartPoint, ChartPointProperties, ChartPointState
from fpd.model.project import Project
from fpd.projects.references import position_label, resolve_position
from fpd.spatial.local_frame import LocalFrame


class ChartPointError(ValueError):
    pass


def point_state(project: Project, chart: Chart, point: ChartPoint) -> ChartPointState:
    reference = point.position_ref
    if isinstance(reference, DepartureTPRef):
        tp = find_by_id(chart.departure_tps, reference.object_id)
        position = tp.position
        label = f"TP · {position_label(project, tp.inputs.der)} · {tp.inputs.turn_altitude_m:g} m"
    else:
        source = resolve_position(project, reference)
        position = GeographicPoint(
            latitude_deg=source.latitude_deg, longitude_deg=source.longitude_deg,
        )
        label = position_label(project, reference)
    return ChartPointState(
        point=point, label=label, position=position,
        xy=LocalFrame(project.airport.arp).project(position),
    )


def adopt_positions(
    project: Project, chart: Chart, references: list[ChartSourceRef],
) -> list[ChartPointState]:
    # 先完成整批引用解析，再写入；重复选入返回已有用点，不覆盖属性。
    added, selected = [], []
    for reference in references:
        point = next((p for p in chart.points + added if p.position_ref == reference), None)
        if point is None:
            point = ChartPoint(id=new_id(), position_ref=reference)
            added.append(point)
        if all(state.point.id != point.id for state in selected):
            selected.append(point_state(project, chart, point))
    chart.points.extend(added)
    return selected


def edit_points(chart: Chart, point_ids: list[str], changes: ChartPointProperties) -> list[ChartPoint]:
    values = changes.model_dump(exclude_unset=True)
    replacements = []
    for point_id in dict.fromkeys(point_ids):
        previous = find_by_id(chart.points, point_id)
        data = previous.model_dump() | values
        if "constraints" in values:
            data["constraints"] = previous.constraints.model_dump() | values["constraints"]
        replacements.append(ChartPoint.model_validate(data))
    for point in replacements:
        index = chart.points.index(find_by_id(chart.points, point.id))
        chart.points[index] = point
    return replacements


def apply_departure_tp(
    project: Project, chart: Chart, inputs: DepartureTPInput, point_id: str | None = None,
) -> ChartPointState:
    point = find_by_id(chart.points, point_id) if point_id is not None else None
    if point is not None and not isinstance(point.position_ref, DepartureTPRef):
        raise ChartPointError("所选用点不是常规离场 TP，不能替换其基础位置")
    result = preview_departure_tp(project, inputs)
    object_id = point.position_ref.object_id if point else new_id()
    tp = DepartureTP(id=object_id, **result.model_dump())
    if point is None:
        point = ChartPoint(id=new_id(), position_ref=DepartureTPRef(object_id=object_id), role="TP")
        chart.departure_tps.append(tp)
        chart.points.append(point)
    else:
        previous = find_by_id(chart.departure_tps, object_id)
        chart.departure_tps[chart.departure_tps.index(previous)] = tp
    return point_state(project, chart, point)


def remove_point(chart: Chart, point_id: str) -> None:
    point = find_by_id(chart.points, point_id)
    if isinstance(point.position_ref, DepartureTPRef):
        chart.departure_tps.remove(find_by_id(chart.departure_tps, point.position_ref.object_id))
    chart.points.remove(point)
