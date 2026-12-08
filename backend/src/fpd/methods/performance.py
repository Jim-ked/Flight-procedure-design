"""Scalar calculations from the recovered Windmark P793 model.

Source: recovered/GeometryPrimitives/turn-parameter.md.
The 3 deg/s cap belongs to this model, not to every procedure type.
"""

from math import asin, degrees, pi, radians, sqrt, tan

from fpd.model.performance import TasInput, TasResult, TurnInput, TurnResult, WindResult

KMH_PER_KNOT = 1.852


class PerformanceInputError(ValueError):
    def __init__(self, field: str, message: str):
        super().__init__(message)
        self.field = field


def calculate_tas(inputs: TasInput) -> TasResult:
    base_temperature = 288.0 - 0.006496 * inputs.altitude_m
    if base_temperature <= 0:
        raise PerformanceInputError("altitude_m", "计算高度超出本公式定义域")
    temperature = base_temperature + inputs.isa_deviation_c
    if temperature <= 0:
        raise PerformanceInputError("isa_deviation_c", "该高度与 ISA 温差组合使绝对温度不大于零")
    k = 171233.0 * sqrt(temperature) / base_temperature**2.628
    return TasResult(k=k, tas_kt=inputs.ias_kt * k)


def calculate_turn(inputs: TurnInput) -> TurnResult:
    tas = calculate_tas(inputs)
    tas_kmh = tas.tas_kt * KMH_PER_KNOT
    uncapped_rate = 6355.0 * tan(radians(inputs.bank_deg)) / (pi * tas_kmh)
    rate = min(uncapped_rate, 3.0)
    radius = 1000.0 * tas_kmh / (pi * 20.0 * rate)
    wind = None
    if inputs.wind_kt is not None:
        if inputs.wind_kt > tas.tas_kt:
            raise PerformanceInputError("wind_kt", "风速不得大于真空速，无法计算偏流角")
        wind_kmh = inputs.wind_kt * KMH_PER_KNOT
        wind_radius = 1000.0 * wind_kmh / (pi * 20.0 * rate)
        wind = WindResult(
            drift_deg=degrees(asin(inputs.wind_kt / tas.tas_kt)),
            wind_radius_m=wind_radius,
            displacement_per_deg_m=pi / 180.0 * wind_radius,
            displacement_90_deg_m=pi / 2.0 * wind_radius,
            c6_distance_m=(tas_kmh + wind_kmh) / 0.6,
        )
    return TurnResult(
        k=tas.k,
        tas_kt=tas.tas_kt,
        rate_deg_s=rate,
        uncapped_rate_deg_s=uncapped_rate,
        rate_limited=uncapped_rate > 3.0,
        radius_m=radius,
        wind=wind,
    )
