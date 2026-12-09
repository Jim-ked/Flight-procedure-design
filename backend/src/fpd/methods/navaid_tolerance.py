from math import cos, hypot, radians, sin, sqrt

from fpd.model.geometry import Arc, Line
from fpd.model.map import XY
from fpd.model.navaid_tolerance import (
    DmeDistanceResult,
    DmeSlantCorrectionResult,
    VorAngularResult,
    VorDmeFixPoints,
    VorDmeHomingFixResult,
)
from fpd.spatial.curves import polar


class NavaidToleranceInputError(ValueError):
    pass


def dme_distance_tolerance(slant_range_m: float) -> DmeDistanceResult:
    # 直接使用规章米制常量，不把 0.25 NM 转换为 463 m。
    return DmeDistanceResult(tolerance_m=460 + 0.0125 * slant_range_m)


def dme_slant_correction(
    slant_range_m: float, aircraft_altitude_m: float, antenna_elevation_m: float,
) -> DmeSlantCorrectionResult:
    difference = aircraft_altitude_m - antenna_elevation_m
    height = abs(difference)
    if height > slant_range_m:
        raise NavaidToleranceInputError("DME 斜距不能小于航空器与天线的高度差绝对值")
    horizontal = sqrt((slant_range_m - height) * (slant_range_m + height))
    return DmeSlantCorrectionResult(
        antenna_elevation_m=antenna_elevation_m,
        height_difference_m=difference,
        horizontal_range_m=horizontal,
        # 等价于斜距减水平距离，避免小高度差下两个近等数相减。
        correction_m=difference * difference / (slant_range_m + horizontal),
    )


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


def vor_dme_homing_fix(horizontal_range_m: float, dme_tolerance_m: float) -> VorDmeHomingFixResult:
    inner, outer = horizontal_range_m - dme_tolerance_m, horizontal_range_m + dme_tolerance_m
    if inner <= 0:
        raise NavaidToleranceInputError("向台 VOR/DME 定位容差要求名义水平距离大于 DME 容差")
    center = (0.0, 0.0)
    # 局部 +X 从台站指向标称定位点，+Y 为该径向线左侧；与航空器向台方向相反。
    angular = vor_angular_tolerance(center, (outer, 0.0), provides_track_guidance=True)
    accuracy = angular.system_accuracy_deg

    def arc(radius: float) -> Arc:
        return Arc(center=center, radius_m=radius, start_angle_deg=-accuracy, sweep_deg=2 * accuracy)

    return VorDmeHomingFixResult(
        system_accuracy_deg=accuracy,
        reference_axis=angular.reference_axis,
        left_radial=angular.left_boundary, right_radial=angular.right_boundary,
        nominal_arc=arc(horizontal_range_m), inner_arc=arc(inner), outer_arc=arc(outer),
        points=VorDmeFixPoints(
            nominal=(horizontal_range_m, 0.0),
            left_inner=polar(center, inner, radians(accuracy)),
            left_outer=angular.left_boundary.end,
            right_inner=polar(center, inner, radians(-accuracy)),
            right_outer=angular.right_boundary.end,
        ),
    )
