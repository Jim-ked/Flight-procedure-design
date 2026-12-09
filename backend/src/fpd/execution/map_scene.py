from math import hypot

from fpd.execution.legs import leg_geometry
from fpd.execution.navaid_tolerance import map_vor_construction
from fpd.model.base import find_by_id
from fpd.model.data import Position, Runway
from fpd.model.map import MapPoint, MapRunway, MapScene
from fpd.model.project import Project
from fpd.spatial.nominal_display import display_track
from fpd.spatial.project_projection import ProjectProjection
from fpd.spatial.spiral_display import display_spiral


def runway_outline(runway: Runway, frame: ProjectProjection) -> MapRunway:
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


def map_scene(project: Project) -> MapScene:
    frame = ProjectProjection(project.airport.arp)

    def point(record_id: str, label: str, position: Position) -> MapPoint:
        return MapPoint(id=record_id, label=label, xy=frame.project(position))

    data = project.datasets
    return MapScene(
        vor_tolerances=[map_vor_construction(project, item) for item in project.vor_tolerances],
        frame=frame.description,
        leg_tracks=[leg_geometry(project, chart.id, leg.id, leg.name, leg.definition)
                    for chart in project.charts for leg in chart.legs if leg.definition is not None],
        wind_spirals=[display_spiral(spiral) for spiral in project.wind_spirals],
        nominal_tracks=[display_track(turn) for turn in project.nominal_turns],
        arp=point(project.airport.id, "ARP", project.airport.arp),
        obstacles=[point(row.id, row.ident, row.position) for row in data.obstacles],
        fixes=[point(row.id, row.label, row.position) for row in data.fixes],
        navaids=[
            point(row.id, f"{row.ident or row.name} · {row.facility_type}", row.position)
            for row in data.navaids
        ],
        runways=[runway_outline(row, frame) for row in data.runways],
    )
