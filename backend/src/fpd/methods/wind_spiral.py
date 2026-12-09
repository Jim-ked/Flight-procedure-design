from math import atan2, degrees, dist, pi, radians

from fpd.model.geometry import Circle
from fpd.model.map import XY, ProjectionFrame
from fpd.model.performance import TurnResult
from fpd.model.wind_spiral import SingleSpiralInput, SpiralCurve, SpiralResult
from fpd.spatial.curves import polar
from fpd.spatial.wind_spiral import spiral_point


class SpiralInputError(ValueError):
    pass


def construct_spiral(
    start: XY,
    direction_point: XY,
    inputs: SingleSpiralInput,
    performance: TurnResult,
    frame: ProjectionFrame,
) -> SpiralResult:
    if dist(start, direction_point) < 1e-6:
        raise SpiralInputError("基准起点与方向点重合，无法确定构造方向")
    heading = atan2(start[1] - direction_point[1], start[0] - direction_point[0])
    sign = 1 if inputs.turn_direction == "left" else -1
    if inputs.direction_mode == "inbound":
        heading -= sign * pi / 2
    center = polar(start, performance.radius_m, heading + pi)
    wind = performance.wind
    start_angle = inputs.start_angle_deg + (wind.drift_deg if inputs.start_add_drift else 0)
    end_angle = inputs.end_angle_deg + (wind.drift_deg if inputs.end_add_drift else 0)
    if start_angle == end_angle:
        raise SpiralInputError("实际起止参数角相同，无法生成曲线")
    curve = SpiralCurve(
        center=center,
        heading_deg=degrees(heading),
        turn_direction=inputs.turn_direction,
        radius_m=performance.radius_m,
        wind_radius_m=wind.wind_radius_m,
        drift_deg=wind.drift_deg,
        offset_m=inputs.offset_m,
        start_angle_deg=start_angle,
        end_angle_deg=end_angle,
    )

    def base_point(angle: float) -> XY:
        return polar(center, performance.radius_m, heading + sign * radians(angle))

    options = inputs.output_options
    return SpiralResult(
        frame=frame,
        curve=curve,
        performance=performance,
        base_circle=Circle(center=center, radius_m=performance.radius_m)
        if options.base_circle
        else None,
        start_edge=[spiral_point(curve, start_angle), base_point(start_angle), center]
        if options.start_edge
        else None,
        end_edge=[center, base_point(end_angle), spiral_point(curve, end_angle)]
        if options.end_edge
        else None,
    )
