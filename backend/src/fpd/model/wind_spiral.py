from typing import Literal

from pydantic import Field

from fpd.model.base import Entity, Model
from fpd.model.data import ToolPositionRef
from fpd.model.geometry import Circle
from fpd.model.map import XY, MapSpiral, ProjectionFrame
from fpd.model.performance import TasInput, TurnResult


class SpiralOutputOptions(Model):
    base_circle: bool = False
    start_edge: bool = False
    end_edge: bool = False


class SingleSpiralInput(TasInput):
    name: str = Field(min_length=1)
    start: ToolPositionRef
    direction_point: ToolPositionRef
    direction_mode: Literal["start_edge", "inbound"] = "start_edge"
    bank_deg: float = Field(gt=0, lt=90)
    wind_kt: float = Field(ge=0)
    turn_direction: Literal["left", "right"]
    offset_m: float = Field(ge=0)
    start_angle_deg: float = Field(ge=0, le=360)
    end_angle_deg: float = Field(ge=0, le=360)
    start_add_drift: bool = False
    end_add_drift: bool = False
    output_options: SpiralOutputOptions = Field(default_factory=SpiralOutputOptions)


class SpiralCurve(Model):
    model_id: Literal["windmark.p7a5"] = "windmark.p7a5"
    role: Literal["construction"] = "construction"
    center: XY
    heading_deg: float
    turn_direction: Literal["left", "right"]
    radius_m: float
    wind_radius_m: float
    drift_deg: float
    offset_m: float
    start_angle_deg: float
    end_angle_deg: float


class SpiralResult(Model):
    frame: ProjectionFrame
    curve: SpiralCurve
    base_circle: Circle | None
    start_edge: list[XY] | None
    end_edge: list[XY] | None
    performance: TurnResult


class SingleSpiral(Entity):
    procedure_id: str | None = None
    method_id: Literal["wind_spiral.single"] = "wind_spiral.single"
    inputs: SingleSpiralInput
    result: SpiralResult


class SpiralState(Model):
    object: SingleSpiral
    map_spiral: MapSpiral


class SpiralPreview(Model):
    result: SpiralResult
    map_spiral: MapSpiral
