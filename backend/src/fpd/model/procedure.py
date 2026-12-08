from typing import Annotated, Literal

from pydantic import Field, JsonValue

from fpd.model.base import Entity, Model
from fpd.model.data import PointUseRef, RunwayRef
from fpd.model.leg import GeodesicLegDefinition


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
