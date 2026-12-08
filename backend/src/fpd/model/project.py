from typing import Literal

from pydantic import Field

from fpd.model.base import Entity
from fpd.model.data import Airport, Datasets
from fpd.model.map_view import MapViewSettings
from fpd.model.nominal import NominalTurn
from fpd.model.procedure import Chart, Procedure
from fpd.model.wind_spiral import SingleSpiral


class Project(Entity):
    format_version: Literal[1] = 1
    name: str
    airport: Airport
    datasets: Datasets
    charts: list[Chart] = Field(default_factory=list)
    procedures: list[Procedure] = Field(default_factory=list)
    nominal_turns: list[NominalTurn] = Field(default_factory=list)
    wind_spirals: list[SingleSpiral] = Field(default_factory=list)
    map_views: dict[str, MapViewSettings] = Field(default_factory=dict)
