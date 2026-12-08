from typing import Literal

from pydantic import Field

from fpd.model.base import Model
from fpd.model.data import PointUseRef

XY = tuple[float, float]


class DisplayFrame(Model):
    id: str = "arp-aeqd"
    proj_definition: str
    unit: Literal["m"] = "m"
    datum_assumption: str = "WGS84 for development; source datum not confirmed"


class MapPoint(Model):
    id: str
    label: str
    xy: XY


class MapRunway(Model):
    id: str
    label: str
    ring: list[XY]


class MapUsePoint(MapPoint):
    reference: PointUseRef
    passing: Literal["fly_by", "fly_over"] | None = None
    reporting: Literal["compulsory", "on_request"] | None = None
    annotation: str = ""


class MapCurve(Model):
    id: str
    label: str
    coordinates: list[XY]
    key_points: list[XY]


class MapSpiral(MapCurve):
    base_circle: list[XY] | None
    start_edge: list[XY] | None
    end_edge: list[XY] | None


class LegGeometry(MapCurve):
    chart_id: str
    distance_m: float
    initial_true_bearing_deg: float


class MapScene(Model):
    leg_tracks: list[LegGeometry] = Field(default_factory=list)
    frame: DisplayFrame
    arp: MapPoint
    obstacles: list[MapPoint]
    fixes: list[MapPoint]
    navaids: list[MapPoint]
    runways: list[MapRunway]
    nominal_tracks: list[MapCurve]
    wind_spirals: list[MapSpiral]
    procedure_points: dict[str, list[MapUsePoint]] = Field(default_factory=dict)
