from typing import Annotated, Literal

from pydantic import Field, JsonValue

from fpd.model.base import Entity, Model


class Position(Model):
    latitude_deg: float
    longitude_deg: float
    definition: dict[str, JsonValue]
    published: dict[str, JsonValue] = Field(default_factory=dict)


class Record(Entity):
    sources: list[dict[str, JsonValue]] = Field(default_factory=list)
    published: dict[str, JsonValue] = Field(default_factory=dict)


class Airport(Record):
    icao: str
    name: str
    arp: Position
    elevation_m: float | None = None
    magnetic_variation_deg_east: float | None = None
    source_horizontal_datum: str | None = None
    source_vertical_datum: str | None = None


class Fix(Record):
    label: str
    position: Position


class Obstacle(Record):
    ident: str
    name: str
    position: Position
    top_elevation_m: float | None = None
    ground_elevation_m: float | None = None
    own_height_m: float | None = None


class Navaid(Record):
    ident: str | None
    name: str
    facility_type: str
    facility_group: str
    position: Position
    frequency: dict[str, JsonValue] | None = None
    channel: str | None = None
    dme_antenna_elevation_m: float | None = None


class RunwayPosition(Entity):
    position: Position
    elevation_m: float | None = None


class RunwayDirection(Entity):
    designator: str
    physical_end_id: str | None
    threshold_id: str | None
    departure_end_id: str | None
    true_bearing_deg: float | None
    magnetic_bearing_deg: float | None
    published: dict[str, JsonValue] = Field(default_factory=dict)


class Runway(Record):
    name: str
    length_m: float
    width_m: float
    positions: list[RunwayPosition]
    directions: list[RunwayDirection]


class Datasets(Model):
    obstacles: list[Obstacle]
    fixes: list[Fix]
    runways: list[Runway]
    navaids: list[Navaid]


class RecordRef(Model):
    kind: Literal["fix", "navaid", "obstacle"]
    id: str


class AirportRef(Model):
    kind: Literal["airport"] = "airport"
    role: Literal["arp"] = "arp"


class RunwayRef(Model):
    kind: Literal["runway"] = "runway"
    id: str
    direction_id: str
    role: Literal["der", "threshold", "physical_end"]


PositionRef = Annotated[RecordRef | AirportRef | RunwayRef, Field(discriminator="kind")]


class ChartPointInput(Model):
    kind: Literal["chart_point"] = "chart_point"
    chart_id: str
    point_id: str


ToolPositionRef = Annotated[PositionRef | ChartPointInput, Field(discriminator="kind")]


class GridPoint(Model):
    """A drawing position in the project's fixed grid, not a registered fix."""

    kind: Literal["grid_point"] = "grid_point"
    xy: tuple[float, float]


DrawingPosition = Annotated[ToolPositionRef | GridPoint, Field(discriminator="kind")]


class ChartRecordRef(RecordRef):
    kind: Literal["fix", "navaid"]


ChartSourceRef = Annotated[ChartRecordRef | AirportRef | RunwayRef, Field(discriminator="kind")]


class DepartureTPRef(Model):
    kind: Literal["departure_tp"] = "departure_tp"
    object_id: str


ChartPointRef = Annotated[ChartSourceRef | DepartureTPRef, Field(discriminator="kind")]
