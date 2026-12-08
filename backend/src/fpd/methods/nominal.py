"""Local line/arc construction; see docs/software/nominal-turn.md."""

from math import acos, atan2, degrees, dist, pi, radians
from typing import Literal

from fpd.model.geometry import Arc, Line
from fpd.model.map import XY
from fpd.model.nominal import NominalGeometry
from fpd.spatial.curves import polar


class NominalInputError(ValueError):
    pass


def construct_turn(
    start: XY,
    turn: XY,
    radius: float,
    direction: Literal["left", "right"],
    *,
    angle_deg: float | None = None,
    exit_point: XY | None = None,
) -> NominalGeometry:
    if dist(start, turn) < 1e-6:
        raise NominalInputError("起点与转弯点重合，无法确定入航方向")
    heading = atan2(turn[1] - start[1], turn[0] - start[0])
    sign = 1 if direction == "left" else -1
    center = polar(turn, radius, heading + sign * pi / 2)
    initial = heading - sign * pi / 2
    if exit_point is not None:
        distance = dist(center, exit_point)
        if distance <= radius:
            raise NominalInputError("出口点须位于转弯圆外，才能连接出航切线")
        bearing = atan2(exit_point[1] - center[1], exit_point[0] - center[0])
        tangent_angle = bearing - sign * acos(radius / distance)
        sweep = sign * ((sign * (tangent_angle - initial)) % (2 * pi))
    else:
        sweep = sign * radians(angle_deg)
    turn_exit = polar(center, radius, initial + sweep)
    return NominalGeometry(
        inbound=Line(start=start, end=turn),
        arc=Arc(
            center=center,
            radius_m=radius,
            start_angle_deg=degrees(initial),
            sweep_deg=degrees(sweep),
        ),
        turn_exit=turn_exit,
        outbound=Line(start=turn_exit, end=exit_point) if exit_point is not None else None,
    )
