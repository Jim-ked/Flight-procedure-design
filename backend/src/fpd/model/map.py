from typing import Literal

from pydantic import Field

from fpd.model.base import Model

XY = tuple[float, float]


class ProjectionFrame(Model):
    id: str
    epsg: int
    central_meridian_deg: int
    proj_definition: str
    unit: Literal["m"] = "m"
    coordinate_assumption: str = "Numeric coordinates projected as CGCS2000; no datum transformation"


class MapPoint(Model):
    id: str
    label: str
    xy: XY


class MapRunway(Model):
    id: str
    label: str
    ring: list[XY]
    positions: dict[str, XY]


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


class MapVorTolerance(Model):
    id: str
    label: str
    chart_id: str | None
    reference_axis: list[XY]
    boundaries: list[list[XY]]


class MapScene(Model):
    vor_tolerances: list[MapVorTolerance] = Field(default_factory=list)
    leg_tracks: list[LegGeometry] = Field(default_factory=list)
    frame: ProjectionFrame
    arp: MapPoint
    obstacles: list[MapPoint]
    fixes: list[MapPoint]
    navaids: list[MapPoint]
    runways: list[MapRunway]
    nominal_tracks: list[MapCurve]
    wind_spirals: list[MapSpiral]
