from typing import Annotated, Literal

from pydantic import Field

from fpd.model.base import Model
from fpd.model.data import RunwayRef


class LegRecordRef(Model):
    kind: Literal["fix", "navaid"]
    id: str


LegEndpoint = Annotated[LegRecordRef | RunwayRef, Field(discriminator="kind")]


class GeodesicLegDefinition(Model):
    kind: Literal["geodesic"] = "geodesic"
    start: LegEndpoint
    end: LegEndpoint

