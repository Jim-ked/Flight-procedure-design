from math import hypot

from fpd.execution.legs import leg_geometry
from fpd.execution.navaid_tolerance import map_vor_construction
from fpd.model.data import Runway
from fpd.model.map import XY, MapPoint, MapRunway, MapScene
from fpd.model.project import Project
from fpd.spatial.nominal_display import display_track
from fpd.spatial.spiral_display import display_spiral


def runway_outline(runway: Runway, positions: dict[str, XY]) -> MapRunway:
    first, second = runway.directions
    start = positions[first.physical_end_id]
    end = positions[second.physical_end_id]
    dx, dy = end[0] - start[0], end[1] - start[1]
    length = hypot(dx, dy)
    nx, ny = -dy / length * runway.width_m / 2, dx / length * runway.width_m / 2
    ring = [
        (start[0] + nx, start[1] + ny),
        (start[0] - nx, start[1] - ny),
        (end[0] - nx, end[1] - ny),
        (end[0] + nx, end[1] + ny),
    ]
    return MapRunway(id=runway.id, label=runway.name, ring=[*ring, ring[0]], positions=positions)


def map_scene(project: Project) -> MapScene:
    grid = project.grid

    data = project.datasets
    return MapScene(
        vor_tolerances=[map_vor_construction(project, item) for item in project.vor_tolerances],
        frame=grid.projection.description,
        leg_tracks=[leg_geometry(project, chart.id, leg.id, leg.name, leg.definition)
                    for chart in project.charts for leg in chart.legs if leg.definition is not None],
        wind_spirals=[display_spiral(spiral) for spiral in project.wind_spirals],
        nominal_tracks=[display_track(turn) for turn in project.nominal_turns],
        arp=MapPoint(id=project.airport.id, label="ARP", xy=grid.arp),
        obstacles=[
            MapPoint(id=row.id, label=row.ident, xy=grid.points["obstacle"][row.id])
            for row in data.obstacles
        ],
        fixes=[
            MapPoint(id=row.id, label=row.label, xy=grid.points["fix"][row.id])
            for row in data.fixes
        ],
        navaids=[
            MapPoint(
                id=row.id, label=f"{row.ident or row.name} · {row.facility_type}",
                xy=grid.points["navaid"][row.id],
            )
            for row in data.navaids
        ],
        runways=[runway_outline(row, grid.runways[row.id]) for row in data.runways
                 if len(row.directions) == 2 and all(d.physical_end_id is not None for d in row.directions)],
    )
