from math import cos, hypot, radians, sin

from fpd.model.geometry import Line
from fpd.model.map import XY
from fpd.model.navaid_tolerance import VorAngularResult


class NavaidToleranceInputError(ValueError):
    pass


def vor_angular_tolerance(
    station: XY, target: XY, provides_track_guidance: bool,
) -> VorAngularResult:
    dx, dy = target[0] - station[0], target[1] - station[1]
    distance = hypot(dx, dy)
    if distance < 1e-6:
        raise NavaidToleranceInputError("导航台与目标位置重合，无法确定容差方向")
    accuracy = 5.2 if provides_track_guidance else 4.5
    c, s = cos(radians(accuracy)), sin(radians(accuracy))

    def boundary(sign: int) -> Line:
        return Line(start=station, end=(
            station[0] + dx * c - sign * dy * s,
            station[1] + sign * dx * s + dy * c,
        ))

    return VorAngularResult(
        system_accuracy_deg=accuracy,
        grid_distance_m=distance,
        reference_axis=Line(start=station, end=target),
        left_boundary=boundary(1),
        right_boundary=boundary(-1),
    )
