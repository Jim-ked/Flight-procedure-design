from fpd.model.base import find_by_id
from fpd.model.data import AirportRef, Position, PositionRef, ResultPointRef, RunwayRef
from fpd.model.nominal import NominalTurn
from fpd.model.project import Project


class ResultReferenceError(ValueError):
    pass


def resolve_result_turn(
    project: Project, reference: ResultPointRef, procedure_id: str
) -> NominalTurn:
    turn = find_by_id(project.nominal_turns, reference.object_id)
    if turn.procedure_id not in (None, procedure_id):
        raise ResultReferenceError("只能引用工程构造或当前程序的转弯出口")
    return turn


def resolve_position(project: Project, reference: PositionRef) -> Position:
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


def position_label(project: Project, reference: PositionRef) -> str:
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
