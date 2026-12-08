"""Parametric Windmark curve and display sampling, independent of project state."""

from math import ceil, cos, radians, sin, sqrt

from fpd.model.map import XY
from fpd.model.wind_spiral import SpiralCurve


def spiral_point(curve: SpiralCurve, angle_deg: float) -> XY:
    theta = radians(angle_deg)
    sign = 1 if curve.turn_direction == "left" else -1
    angle = radians(curve.heading_deg) + sign * theta
    wind_angle = angle - sign * radians(curve.drift_deg)
    q = theta * curve.wind_radius_m + curve.offset_m
    # Vector form of P7A5's radius and asin correction; q >= 0 in this method.
    return (
        curve.center[0] + curve.radius_m * cos(angle) + q * cos(wind_angle),
        curve.center[1] + curve.radius_m * sin(angle) + q * sin(wind_angle),
    )


def sample_spiral(curve: SpiralCurve, tolerance_m: float = 0.25) -> list[XY]:
    largest_angle = radians(max(curve.start_angle_deg, curve.end_angle_deg))
    # |P''(theta)| <= R + q_max + 2E; linear interpolation error <= M * step^2 / 8.
    bound = curve.radius_m + curve.offset_m + largest_angle * curve.wind_radius_m
    bound += 2 * curve.wind_radius_m
    max_step = sqrt(8 * tolerance_m / bound)
    span = curve.end_angle_deg - curve.start_angle_deg
    steps = max(1, ceil(abs(radians(span)) / max_step))
    return [
        spiral_point(curve, curve.start_angle_deg + span * index / steps)
        for index in range(steps)
    ] + [spiral_point(curve, curve.end_angle_deg)]
