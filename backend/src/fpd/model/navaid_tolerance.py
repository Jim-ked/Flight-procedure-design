from typing import Literal

from pydantic import Field

from fpd.model.base import Entity, Model
from fpd.model.data import RecordRef, ToolPositionRef
from fpd.model.geometry import Line
from fpd.model.map import MapVorTolerance, ProjectionFrame


class NavaidRef(RecordRef):
    kind: Literal["navaid"] = "navaid"


class VorAngularInput(Model):
    station: NavaidRef
    target: ToolPositionRef
    provides_track_guidance: bool


class VorAngularResult(Model):
    role: Literal["angular_tolerance"] = "angular_tolerance"
    rule_id: Literal["AC-97-FS-005R1:I-2-2:table-1"] = "AC-97-FS-005R1:I-2-2:table-1"
    system_accuracy_deg: float
    grid_distance_m: float
    reference_axis: Line
    left_boundary: Line
    right_boundary: Line


class VorAngularPreview(Model):
    inputs: VorAngularInput
    frame: ProjectionFrame
    result: VorAngularResult


class VorAngularConstruction(VorAngularPreview, Entity):
    method_id: Literal["tolerance.vor_angular"] = "tolerance.vor_angular"
    chart_id: str | None = None


class VorAngularState(Model):
    object: VorAngularConstruction
    map_construction: MapVorTolerance


class DmeDistanceInput(Model):
    station: NavaidRef
    slant_range_m: float = Field(gt=0, description="DME 至天线的斜距，米；不是图面平距")


class DmeDistanceResult(Model):
    role: Literal["distance_tolerance"] = "distance_tolerance"
    rule_id: Literal["AC-97-FS-005R1:I-2-2:2.4.4"] = "AC-97-FS-005R1:I-2-2:2.4.4"
    tolerance_m: float = Field(description="单侧距离容差，米；结果表示 ± 此值")


class DmeDistanceCalculation(Model):
    inputs: DmeDistanceInput
    result: DmeDistanceResult
