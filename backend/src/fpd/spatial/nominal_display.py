"""Display approximation only. Analytic geometry remains in the saved result."""

from math import acos, ceil, dist, radians

from pyproj import Transformer

from fpd.model.geometry import Line
from fpd.model.map import XY, DisplayFrame, MapCurve
from fpd.model.nominal import NominalTurn
from fpd.spatial.curves import polar


def sample_line(line: Line) -> list[XY]:
    steps = max(1, ceil(dist(line.start, line.end) / 1000))
    return [
        tuple(a + (b - a) * index / steps for a, b in zip(line.start, line.end))
        for index in range(steps + 1)
    ]


def display_track(turn: NominalTurn, frame: DisplayFrame) -> MapCurve:
    geometry = turn.result.geometry
    arc = geometry.arc
    # At most 0.25 m chord sagitta in the construction plane.
    max_step = 2 * acos(1 - min(0.25 / arc.radius_m, 1))
    steps = max(1, ceil(abs(radians(arc.sweep_deg)) / max_step))
    points = sample_line(geometry.inbound)
    points.extend(
        polar(
            arc.center, arc.radius_m, radians(arc.start_angle_deg + arc.sweep_deg * index / steps)
        )
        for index in range(1, steps + 1)
    )
    keys = [geometry.inbound.start, geometry.inbound.end, geometry.turn_exit]
    if geometry.outbound is not None:
        points.extend(sample_line(geometry.outbound)[1:])
        keys.append(geometry.outbound.end)
    transformer = Transformer.from_crs(
        turn.result.frame.proj_definition,
        frame.proj_definition,
        always_xy=True,
    )

    def transform(point: XY) -> XY:
        return transformer.transform(*point, errcheck=True)

    return MapCurve(
        id=turn.id,
        label=turn.inputs.name,
        coordinates=[transform(point) for point in points],
        key_points=[transform(point) for point in keys],
    )
