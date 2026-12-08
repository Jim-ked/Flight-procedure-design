from fpd.model.coordinates import (
    CoordinateInput,
    CoordinateSource,
    GeodesicDirectInput,
    GeodesicInverseInput,
    GeodesicResult,
    GeographicPoint,
    LocalCoordinateResult,
    LocalForwardInput,
    LocalInverseInput,
)
from fpd.model.project import Project
from fpd.projects.references import resolve_position
from fpd.spatial import geodesic
from fpd.spatial.local_frame import LocalFrame


def resolve_coordinate(project: Project, source: CoordinateSource) -> GeographicPoint:
    point = source if isinstance(source, CoordinateInput) else resolve_position(project, source)
    return GeographicPoint(latitude_deg=point.latitude_deg, longitude_deg=point.longitude_deg)


def local_forward(project: Project, inputs: LocalForwardInput) -> LocalCoordinateResult:
    point = resolve_coordinate(project, inputs.position)
    frame = LocalFrame(project.airport.arp)
    xy = frame.project(point)
    return LocalCoordinateResult(frame=frame.description, xy=xy, position=point)


def local_inverse(project: Project, inputs: LocalInverseInput) -> LocalCoordinateResult:
    frame = LocalFrame(project.airport.arp)
    longitude, latitude = frame.unproject(inputs.east_m, inputs.north_m)
    return LocalCoordinateResult(
        frame=frame.description,
        xy=(inputs.east_m, inputs.north_m),
        position=GeographicPoint(latitude_deg=latitude, longitude_deg=longitude),
    )


def geodesic_direct(project: Project, inputs: GeodesicDirectInput) -> GeodesicResult:
    return geodesic.direct(
        resolve_coordinate(project, inputs.origin), inputs.true_bearing_deg, inputs.distance_m
    )


def geodesic_inverse(project: Project, inputs: GeodesicInverseInput) -> GeodesicResult:
    return geodesic.inverse(
        resolve_coordinate(project, inputs.start), resolve_coordinate(project, inputs.end)
    )
