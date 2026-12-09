from typing import Literal

from pydantic import Field

from fpd.model.base import Entity, Model
from fpd.model.coordinates import GeographicPoint
from fpd.model.data import RunwayRef
from fpd.model.map import XY, ProjectionFrame


class DerRef(RunwayRef):
    role: Literal["der"] = "der"


class DepartureTPInput(Model):
    der: DerRef
    turn_altitude_m: float = Field(description="目标转弯绝对标高，米，与 DER 标高同基准")
    pdg_percent: float = Field(default=3.3, ge=3.3, description="程序设计梯度，百分数")


class DepartureTPPreview(Model):
    method_id: Literal["position.departure_tp"] = "position.departure_tp"
    rule_id: Literal["AC-97-FS-005R1:I-3-3:3.3.5.2"] = "AC-97-FS-005R1:I-3-3:3.3.5.2"
    inputs: DepartureTPInput
    der_elevation_m: float
    initial_height_m: Literal[5.0] = 5.0
    true_bearing_deg: float
    distance_m: float
    der_position: GeographicPoint
    position: GeographicPoint
    frame: ProjectionFrame
    xy: XY


class DepartureTP(DepartureTPPreview, Entity):
    """航图采用的 TP，保存有效输入及未舍入的计算结果。"""
