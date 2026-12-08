from math import hypot

from fpd.model.base import find_by_id
from fpd.model.data import Position, Runway
from fpd.model.map import MapPoint, MapRunway, MapScene, MapUsePoint
from fpd.model.procedure import Procedure
from fpd.model.project import Project
from fpd.projects.references import resolve_position
from fpd.spatial.local_frame import LocalFrame
from fpd.spatial.nominal_display import display_track
from fpd.spatial.spiral_display import display_spiral


def runway_outline(runway: Runway, frame: LocalFrame) -> MapRunway:
    first, second = runway.directions
    start = frame.project(find_by_id(runway.positions, first.physical_end_id).position)
    end = frame.project(find_by_id(runway.positions, second.physical_end_id).position)
    dx, dy = end[0] - start[0], end[1] - start[1]
    length = hypot(dx, dy)
    nx, ny = -dy / length * runway.width_m / 2, dx / length * runway.width_m / 2
    ring = [
        (start[0] + nx, start[1] + ny),
        (start[0] - nx, start[1] - ny),
        (end[0] - nx, end[1] - ny),
        (end[0] + nx, end[1] + ny),
    ]
    return MapRunway(id=runway.id, label=runway.name, ring=[*ring, ring[0]])


def procedure_points(project: Project, procedure: Procedure) -> list[MapUsePoint]:
    frame = LocalFrame(project.airport.arp)
    return [
        MapUsePoint(
            id=use.id,
            label=use.role,
            reference=use.position_ref,
            xy=frame.project(resolve_position(project, use.position_ref)),
            passing=use.passing,
            reporting=use.reporting,
            annotation=use.annotation,
        )
        for use in procedure.point_uses
    ]


def map_scene(project: Project) -> MapScene:
    frame = LocalFrame(project.airport.arp)

    def point(record_id: str, label: str, position: Position) -> MapPoint:
        return MapPoint(id=record_id, label=label, xy=frame.project(position))

    data = project.datasets
    return MapScene(
        frame=frame.description,
        procedure_points={item.id: procedure_points(project, item) for item in project.procedures},
        wind_spirals=[display_spiral(spiral, frame.description) for spiral in project.wind_spirals],
        nominal_tracks=[display_track(turn, frame.description) for turn in project.nominal_turns],
        arp=point(project.airport.id, "ARP", project.airport.arp),
        obstacles=[point(row.id, row.ident, row.position) for row in data.obstacles],
        fixes=[point(row.id, row.label, row.position) for row in data.fixes],
        navaids=[
            point(row.id, f"{row.ident or row.name} · {row.facility_type}", row.position)
            for row in data.navaids
        ],
        runways=[runway_outline(row, frame) for row in data.runways],
    )
