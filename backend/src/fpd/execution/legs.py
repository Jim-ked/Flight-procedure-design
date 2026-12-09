from math import ceil

from pyproj import Geod

from fpd.model.base import new_id
from fpd.model.coordinates import GeographicPoint
from fpd.model.leg import GeodesicLegDefinition
from fpd.model.map import LegGeometry
from fpd.model.procedure import Chart, FlightLeg
from fpd.model.project import Project
from fpd.procedures.legs import InvalidLegEdit
from fpd.projects.references import position_label, resolve_position
from fpd.spatial.project_projection import ProjectProjection


def leg_geometry(
    project: Project, chart_id: str, leg_id: str, name: str, definition: GeodesicLegDefinition
) -> LegGeometry:
    start = resolve_position(project, definition.start)
    end = resolve_position(project, definition.end)
    geod = Geod(ellps="WGS84")
    bearing, _, distance = geod.inv(
        start.longitude_deg, start.latitude_deg, end.longitude_deg, end.latitude_deg
    )
    if distance <= 0:
        raise InvalidLegEdit("起终点位置重合，不能定义大地线段")
    # 仅为显示采样；端点直接使用原坐标，不做往返换算或舍入。
    count = max(1, ceil(distance / 1000))
    intermediate = geod.npts(
        start.longitude_deg, start.latitude_deg, end.longitude_deg, end.latitude_deg, count - 1
    ) if count > 1 else []
    frame = ProjectProjection(project.airport.arp)
    first, last = frame.project(start), frame.project(end)
    coordinates = [first, *[
        frame.project(GeographicPoint(longitude_deg=lon, latitude_deg=lat))
        for lon, lat in intermediate
    ], last]
    return LegGeometry(
        id=leg_id, chart_id=chart_id,
        label=name or f"{position_label(project, definition.start)} → {position_label(project, definition.end)}",
        coordinates=coordinates,
        key_points=[first, last], distance_m=distance,
        initial_true_bearing_deg=bearing % 360,
    )


def create_leg(
    project: Project, chart: Chart, name: str, definition: GeodesicLegDefinition | None
) -> FlightLeg:
    leg = FlightLeg(id=new_id(), name=name, definition=definition)
    if definition is not None:
        leg_geometry(project, chart.id, leg.id, name, definition)
    chart.legs.append(leg)
    return leg


def edit_leg(
    project: Project, chart_id: str, leg: FlightLeg, name: str | None,
    definition: GeodesicLegDefinition,
) -> None:
    label = leg.name if name is None else name
    leg_geometry(project, chart_id, leg.id, label, definition)
    leg.name = label
    leg.definition = definition
