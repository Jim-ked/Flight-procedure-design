from typing import Annotated, Literal

from pydantic import Field, JsonValue, model_validator

from fpd.model.base import Entity, Model
from fpd.model.coordinates import GeographicPoint
from fpd.model.data import ChartPointRef, DepartureTPRef, PointUseRef, RunwayRef
from fpd.model.key_positions import DepartureTP
from fpd.model.leg import GeodesicLegDefinition
from fpd.model.map import XY


class AltitudeConstraint(Model):
    value_m: float
    relation: Literal["at", "at_or_above", "at_or_below", "unknown"]


class Constraints(Model):
    altitude: AltitudeConstraint | None = None
    max_ias_kt: float | None = None


class PointUseProperties(Model):
    role: str
    passing: Literal["fly_by", "fly_over"] | None = None
    reporting: Literal["compulsory", "on_request"] | None = None
    annotation: str = ""
    constraints: Constraints = Field(default_factory=Constraints)


class PointUse(PointUseProperties, Entity):
    position_ref: PointUseRef
    published: dict[str, JsonValue] = Field(default_factory=dict)


class ChartPointProperties(PointUseProperties):
    role: str = ""


class ChartPoint(ChartPointProperties, Entity):
    position_ref: ChartPointRef


class ChartPointState(Model):
    point: ChartPoint
    label: str
    position: GeographicPoint
    xy: XY


class UseAnchor(Model):
    kind: Literal["point_use"] = "point_use"
    point_use_id: str


class AltitudeEvent(Model):
    kind: Literal["altitude_event"] = "altitude_event"
    altitude_m: float
    relation: Literal["at_or_above"] = "at_or_above"


class Occurrence(Entity):
    anchor: Annotated[UseAnchor | AltitudeEvent, Field(discriminator="kind")]


class ProcedurePath(Entity):
    name: str
    purpose: Literal["main", "transition", "missed_approach"]
    occurrences: list[Occurrence] = Field(default_factory=list)


class SegmentRef(Model):
    path_id: str
    from_occurrence_id: str
    to_occurrence_id: str


class FlightLeg(Entity):
    """未填写 definition 时为组织草稿。"""

    name: str = ""
    definition: GeodesicLegDefinition | None = None


class LegUse(Entity):
    leg_id: str


class Procedure(Entity):
    name: str
    kind: Literal["departure", "arrival", "approach"]
    chart_id: str | None = None
    runway_ref: RunwayRef | None = None
    point_uses: list[PointUse] = Field(default_factory=list)
    leg_uses: list[LegUse] = Field(default_factory=list)
    paths: list[ProcedurePath] = Field(default_factory=list)
    published: dict[str, JsonValue] = Field(default_factory=dict)


class Chart(Entity):
    name: str
    number: str = ""
    legs: list[FlightLeg] = Field(default_factory=list)
    points: list[ChartPoint] = Field(default_factory=list)
    departure_tps: list[DepartureTP] = Field(default_factory=list)

    @model_validator(mode="after")
    def valid_points(self) -> "Chart":
        if len({point.id for point in self.points}) != len(self.points):
            raise ValueError("同一航图内的用点 ID 不能重复")
        refs = [point.position_ref for point in self.points]
        if any(ref in refs[:index] for index, ref in enumerate(refs)):
            raise ValueError("同一航图内的同一位置只能有一份用点属性")
        tp_ids = {tp.id for tp in self.departure_tps}
        if len(tp_ids) != len(self.departure_tps):
            raise ValueError("同一航图内的 TP 结果 ID 不能重复")
        if {ref.object_id for ref in refs if isinstance(ref, DepartureTPRef)} != tp_ids:
            raise ValueError("TP 结果必须与本图用点对应")
        return self
