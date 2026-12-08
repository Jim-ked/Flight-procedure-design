from pyproj import Geod

from fpd.model.coordinates import GeodesicResult, GeographicPoint


def direct(origin: GeographicPoint, bearing_deg: float, distance_m: float) -> GeodesicResult:
    longitude, latitude, _ = Geod(ellps="WGS84").fwd(
        origin.longitude_deg, origin.latitude_deg, bearing_deg, distance_m
    )
    return GeodesicResult(
        start=origin,
        end=GeographicPoint(latitude_deg=latitude, longitude_deg=longitude),
        distance_m=distance_m,
        true_bearing_deg=bearing_deg if distance_m else None,
    )


def inverse(start: GeographicPoint, end: GeographicPoint) -> GeodesicResult:
    bearing, _, distance = Geod(ellps="WGS84").inv(
        start.longitude_deg, start.latitude_deg, end.longitude_deg, end.latitude_deg
    )
    return GeodesicResult(
        start=start,
        end=end,
        distance_m=distance,
        true_bearing_deg=bearing % 360 if distance else None,
    )
