from typing import Annotated, Literal

from pydantic import Field

from fpd.model.base import Model
from fpd.model.data import ToolPositionRef
from fpd.model.map import XY, ProjectionFrame


class GeographicPoint(Model):
    latitude_deg: float = Field(ge=-90, le=90)
    longitude_deg: float = Field(ge=-180, le=180)


class CoordinateInput(GeographicPoint):
    kind: Literal["coordinate"] = "coordinate"


CoordinateSource = Annotated[ToolPositionRef | CoordinateInput, Field(discriminator="kind")]


class ProjectionForwardInput(Model):
    position: CoordinateSource


class ProjectionInverseInput(Model):
    east_m: float = Field(description="当前项目投影平面的东坐标，米")
    north_m: float = Field(description="当前项目投影平面的北坐标，米")


class ProjectionCoordinateResult(Model):
    frame: ProjectionFrame
    xy: XY
    position: GeographicPoint


class GeodesicDirectInput(Model):
    origin: CoordinateSource
    true_bearing_deg: float = Field(ge=0, lt=360, description="从真北顺时针量取的方位，度")
    distance_m: float = Field(ge=0, description="WGS84 椭球面距离，米；不接收 DME 斜距")


class GeodesicInverseInput(Model):
    start: CoordinateSource
    end: CoordinateSource


class GeodesicResult(Model):
    ellipsoid: Literal["WGS84"] = "WGS84"
    start: GeographicPoint
    end: GeographicPoint
    distance_m: float
    true_bearing_deg: float | None
