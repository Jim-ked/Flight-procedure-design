from fpd.methods.key_positions import KeyPositionInputError, departure_tp_distance
from fpd.model.base import find_by_id
from fpd.model.coordinates import GeographicPoint
from fpd.model.key_positions import DepartureTPInput, DepartureTPPreview
from fpd.model.project import Project
from fpd.spatial.geodesic import direct
from fpd.spatial.project_projection import ProjectProjection


def preview_departure_tp(project: Project, inputs: DepartureTPInput) -> DepartureTPPreview:
    runway = find_by_id(project.datasets.runways, inputs.der.id)
    direction = find_by_id(runway.directions, inputs.der.direction_id)
    der = find_by_id(runway.positions, direction.departure_end_id)
    if der.elevation_m is None:
        raise KeyPositionInputError("所选 DER 缺少标高")
    bearing = direction.true_bearing_deg
    if not 0 <= bearing < 360:
        raise KeyPositionInputError("跑道真方位须在 [0, 360) 度范围内")
    distance = departure_tp_distance(der.elevation_m, inputs.turn_altitude_m, inputs.pdg_percent)
    origin = GeographicPoint(
        latitude_deg=der.position.latitude_deg, longitude_deg=der.position.longitude_deg
    )
    point = direct(origin, bearing, distance).end
    frame = ProjectProjection(project.airport.arp)
    return DepartureTPPreview(
        inputs=inputs, der_elevation_m=der.elevation_m, true_bearing_deg=bearing,
        distance_m=distance, der_position=origin, position=point,
        frame=frame.description, xy=frame.project(point),
    )
