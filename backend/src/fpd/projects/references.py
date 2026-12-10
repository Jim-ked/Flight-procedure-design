from fpd.model.base import MissingObject, find_by_id
from fpd.model.data import (
    AirportRef,
    ChartPointInput,
    DepartureTPRef,
    DrawingPosition,
    GridPoint,
    Position,
    PositionRef,
    RunwayRef,
)
from fpd.model.map import XY
from fpd.model.project import Project


def resolve_drawing_xy(project: Project, reference: DrawingPosition) -> XY:
    if isinstance(reference, GridPoint):
        return reference.xy
    if isinstance(reference, ChartPointInput):
        chart = find_by_id(project.charts, reference.chart_id)
        point = find_by_id(chart.points, reference.point_id)
        if isinstance(point.position_ref, DepartureTPRef):
            return find_by_id(chart.departure_tps, point.position_ref.object_id).xy
        return resolve_drawing_xy(project, point.position_ref)
    if isinstance(reference, AirportRef):
        return project.grid.arp
    if isinstance(reference, RunwayRef):
        runway = find_by_id(project.datasets.runways, reference.id)
        direction = find_by_id(runway.directions, reference.direction_id)
        position_id = {
            "der": direction.departure_end_id,
            "threshold": direction.threshold_id,
            "physical_end": direction.physical_end_id,
        }[reference.role]
        if position_id is None:
            raise MissingObject(f"跑道方向 {direction.designator} 尚未提供 {reference.role} 位置")
        return project.grid.runways[runway.id][position_id]
    # Keep missing-record errors consistent with data selection.
    resolve_position(project, reference)
    return project.grid.points[reference.kind][reference.id]


def resolve_position(project: Project, reference: PositionRef | ChartPointInput) -> Position:
    if isinstance(reference, ChartPointInput):
        chart = find_by_id(project.charts, reference.chart_id)
        point = find_by_id(chart.points, reference.point_id)
        if isinstance(point.position_ref, DepartureTPRef):
            tp = find_by_id(chart.departure_tps, point.position_ref.object_id)
            return Position(**tp.position.model_dump(), definition={"kind": "departure_tp"})
        return resolve_position(project, point.position_ref)
    if isinstance(reference, AirportRef):
        return project.airport.arp
    if isinstance(reference, RunwayRef):
        runway = find_by_id(project.datasets.runways, reference.id)
        direction = find_by_id(runway.directions, reference.direction_id)
        position_id = {
            "der": direction.departure_end_id,
            "threshold": direction.threshold_id,
            "physical_end": direction.physical_end_id,
        }[reference.role]
        return find_by_id(runway.positions, position_id).position
    records = {
        "fix": project.datasets.fixes,
        "navaid": project.datasets.navaids,
        "obstacle": project.datasets.obstacles,
    }[reference.kind]
    return find_by_id(records, reference.id).position


def position_label(project: Project, reference: PositionRef | ChartPointInput) -> str:
    if isinstance(reference, ChartPointInput):
        chart = find_by_id(project.charts, reference.chart_id)
        point = find_by_id(chart.points, reference.point_id)
        if isinstance(point.position_ref, DepartureTPRef):
            tp = find_by_id(chart.departure_tps, point.position_ref.object_id)
            return f"TP · {position_label(project, tp.inputs.der)} · {tp.inputs.turn_altitude_m:g} m"
        return position_label(project, point.position_ref)
    if reference.kind == "fix":
        return find_by_id(project.datasets.fixes, reference.id).label
    if reference.kind == "navaid":
        record = find_by_id(project.datasets.navaids, reference.id)
        return f"{record.ident or record.name} · {record.facility_type}"
    if reference.kind == "runway":
        runway = find_by_id(project.datasets.runways, reference.id)
        direction = find_by_id(runway.directions, reference.direction_id)
        role = {"threshold": "入口", "der": "DER", "physical_end": "物理端"}[reference.role]
        return f"{direction.designator} {role}"
    if reference.kind == "airport":
        return f"{project.airport.icao} ARP"
    return find_by_id(project.datasets.obstacles, reference.id).ident


def validate_project_references(project: Project) -> None:
    """Check saved references without calculating a drawing frame or geometry."""
    from fpd.projects.chart_data import reference_records

    references = []
    for chart in project.charts:
        for reference in chart.data_references:
            reference_records(project, reference)
        references.extend(point.position_ref for point in chart.points
                          if not isinstance(point.position_ref, DepartureTPRef))
        references.extend(tp.inputs.der for tp in chart.departure_tps)
        for leg in chart.legs:
            if leg.definition is not None:
                references.extend([leg.definition.start, leg.definition.end])
    references.extend(p.runway_ref for p in project.procedures if p.runway_ref is not None)
    for turn in project.nominal_turns:
        references.extend([turn.inputs.start, turn.inputs.turn_point])
        if turn.inputs.end.kind == "exit_point":
            references.append(turn.inputs.end.exit_point)
    for spiral in project.wind_spirals:
        references.extend([spiral.inputs.start, spiral.inputs.direction_point])
    for tolerance in project.vor_tolerances:
        references.extend([tolerance.inputs.station, tolerance.inputs.target])
    for reference in references:
        if not isinstance(reference, GridPoint):
            resolve_position(project, reference)
