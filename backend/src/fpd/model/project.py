from functools import cached_property
from typing import Literal

from pydantic import Field, model_validator

from fpd.model.base import Entity
from fpd.model.data import Airport, Datasets
from fpd.model.map_view import MapViewSettings
from fpd.model.navaid_tolerance import VorAngularConstruction
from fpd.model.nominal import NominalTurn
from fpd.model.procedure import Chart, Procedure
from fpd.model.table import Datum, ProjectTable
from fpd.model.wind_spiral import SingleSpiral
from fpd.spatial.project_grid import ProjectGrid


class Project(Entity):
    format_version: Literal[3] = 3
    name: str
    airport: Airport
    geographic_datum: Datum
    tables: list[ProjectTable] = Field(default_factory=list)
    charts: list[Chart] = Field(default_factory=list)
    procedures: list[Procedure] = Field(default_factory=list)
    nominal_turns: list[NominalTurn] = Field(default_factory=list)
    wind_spirals: list[SingleSpiral] = Field(default_factory=list)
    vor_tolerances: list[VorAngularConstruction] = Field(default_factory=list)
    map_views: dict[str, MapViewSettings] = Field(default_factory=dict)

    @property
    def datasets(self) -> Datasets:
        from fpd.projects.table_data import business_data

        return business_data(self.tables)

    @cached_property
    def grid(self) -> ProjectGrid:
        return ProjectGrid(self.airport, self.datasets)

    @model_validator(mode="after")
    def valid_leg_references(self) -> "Project":
        if len({table.id for table in self.tables}) != len(self.tables):
            raise ValueError("数据表 ID 不能重复")
        record_ids = [record.id for table in self.tables for record in table.records]
        if len(set(record_ids)) != len(record_ids):
            raise ValueError("内部记录 ID 不能重复")
        charts = {chart.id: chart for chart in self.charts}
        for chart in self.charts:
            if len({leg.id for leg in chart.legs}) != len(chart.legs):
                raise ValueError("同一航图内的航段 ID 不能重复")
        for procedure in self.procedures:
            if procedure.point_sequence:
                chart = charts.get(procedure.chart_id)
                if chart is None or any(item.chart_point_id not in {p.id for p in chart.points} for item in procedure.point_sequence):
                    raise ValueError("程序点序只能引用所属航图的用点")
                if len({item.id for item in procedure.point_sequence}) != len(procedure.point_sequence):
                    raise ValueError("点序中每次经过的 ID 不能重复")
            if not procedure.leg_uses:
                continue
            chart = charts.get(procedure.chart_id)
            if chart is None:
                raise ValueError("引用航段的程序必须归属已有航图")
            leg_ids = {leg.id for leg in chart.legs}
            if any(use.leg_id not in leg_ids for use in procedure.leg_uses):
                raise ValueError("程序引用的航段必须存在于所属航图")
            if len({use.id for use in procedure.leg_uses}) != len(procedure.leg_uses):
                raise ValueError("航段使用 ID 不能重复；重复飞行应建立独立使用记录")
        return self
