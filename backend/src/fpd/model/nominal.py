from typing import Annotated, Literal

from pydantic import Field

from fpd.model.base import Entity, Model
from fpd.model.data import DrawingPosition
from fpd.model.geometry import Arc, Line
from fpd.model.map import XY, MapCurve, ProjectionFrame
from fpd.model.performance import TasInput, TurnResult


class AngleEnd(Model):
    kind: Literal["turn_angle"] = "turn_angle"
    angle_deg: float = Field(gt=0, le=360)


class PointEnd(Model):
    kind: Literal["exit_point"] = "exit_point"
    exit_point: DrawingPosition


class NominalInput(TasInput):
    name: str = Field(min_length=1)
    start: DrawingPosition
    turn_point: DrawingPosition
    bank_deg: float = Field(gt=0, lt=90)
    turn_direction: Literal["left", "right"]
    end: Annotated[AngleEnd | PointEnd, Field(discriminator="kind")]


class NominalGeometry(Model):
    inbound: Line
    arc: Arc
    turn_exit: XY
    outbound: Line | None


class NominalResult(Model):
    frame: ProjectionFrame
    geometry: NominalGeometry
    performance: TurnResult


class NominalTurn(Entity):
    procedure_id: str | None = None
    method_id: Literal["turn.nominal"] = "turn.nominal"
    inputs: NominalInput
    result: NominalResult


class NominalState(Model):
    object: NominalTurn
    map_track: MapCurve


class NominalPreview(Model):
    result: NominalResult
    map_track: MapCurve
