from typing import Annotated, Literal

from pydantic import Field

from fpd.model.base import Entity, Model
from fpd.model.data import PositionRef
from fpd.model.map import XY, DisplayFrame, MapTrack
from fpd.model.performance import TasInput, TurnResult


class AngleEnd(Model):
    kind: Literal["turn_angle"] = "turn_angle"
    angle_deg: float = Field(gt=0, le=360)


class PointEnd(Model):
    kind: Literal["exit_point"] = "exit_point"
    exit_point: PositionRef


class NominalInput(TasInput):
    name: str = Field(min_length=1)
    start: PositionRef
    turn_point: PositionRef
    bank_deg: float = Field(gt=0, lt=90)
    turn_direction: Literal["left", "right"]
    end: Annotated[AngleEnd | PointEnd, Field(discriminator="kind")]


class Line(Model):
    start: XY
    end: XY


class Arc(Model):
    center: XY
    radius_m: float
    start_angle_deg: float
    sweep_deg: float


class NominalGeometry(Model):
    inbound: Line
    arc: Arc
    turn_exit: XY
    outbound: Line | None


class NominalResult(Model):
    frame: DisplayFrame
    geometry: NominalGeometry
    performance: TurnResult


class NominalTurn(Entity):
    method_id: Literal["turn.nominal"] = "turn.nominal"
    inputs: NominalInput
    result: NominalResult


class NominalState(Model):
    object: NominalTurn
    map_track: MapTrack
