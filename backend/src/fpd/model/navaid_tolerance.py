from typing import Literal

from fpd.model.base import Model
from fpd.model.data import ToolPositionRef
from fpd.model.geometry import Line
from fpd.model.map import ProjectionFrame


class NavaidRef(Model):
    kind: Literal["navaid"] = "navaid"
    id: str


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
