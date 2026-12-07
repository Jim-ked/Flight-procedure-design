from fpd.model.base import find_by_id
from fpd.model.data import AirportRef, Position, PositionRef, RunwayRef
from fpd.model.project import Project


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
