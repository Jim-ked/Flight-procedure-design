from typing import Literal

from pydantic import Field

from fpd.model.base import Model


class TasInput(Model):
    ias_kt: float = Field(gt=0)
    altitude_m: float
    isa_deviation_c: float


class TurnInput(TasInput):
    bank_deg: float = Field(gt=0, lt=90)
    wind_kt: float | None = Field(default=None, ge=0)


class TasResult(Model):
    model_id: Literal["windmark.p793"] = "windmark.p793"
    k: float
    tas_kt: float


class WindResult(Model):
    drift_deg: float
    wind_radius_m: float
    displacement_per_deg_m: float
    displacement_90_deg_m: float
    c6_distance_m: float


class TurnResult(TasResult):
    rate_deg_s: float
    uncapped_rate_deg_s: float
    rate_limited: bool
    radius_m: float
    wind: WindResult | None
