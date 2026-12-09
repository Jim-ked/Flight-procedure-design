from fpd.model.coordinates import (
    CoordinateInput,
    CoordinateSource,
    GeodesicDirectInput,
    GeodesicInverseInput,
    GeodesicResult,
    GeographicPoint,
    ProjectionCoordinateResult,
    ProjectionForwardInput,
    ProjectionInverseInput,
)
from fpd.model.project import Project
from fpd.projects.references import resolve_drawing_xy, resolve_position
from fpd.spatial import geodesic


def resolve_coordinate(project: Project, source: CoordinateSource) -> GeographicPoint:
    point = source if isinstance(source, CoordinateInput) else resolve_position(project, source)
    return GeographicPoint(latitude_deg=point.latitude_deg, longitude_deg=point.longitude_deg)


def projection_forward(project: Project, inputs: ProjectionForwardInput) -> ProjectionCoordinateResult:
    point = resolve_coordinate(project, inputs.position)
    frame = project.grid.projection
    xy = frame.project(point) if isinstance(inputs.position, CoordinateInput) else resolve_drawing_xy(project, inputs.position)
    return ProjectionCoordinateResult(frame=frame.description, xy=xy, position=point)


def projection_inverse(project: Project, inputs: ProjectionInverseInput) -> ProjectionCoordinateResult:
    frame = project.grid.projection
    longitude, latitude = frame.unproject(inputs.east_m, inputs.north_m)
    return ProjectionCoordinateResult(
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
