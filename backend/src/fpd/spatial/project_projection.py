from math import floor

from pyproj import CRS, Transformer
from pyproj.enums import TransformDirection

from fpd.model.coordinates import GeographicPoint
from fpd.model.data import Position
from fpd.model.map import XY, ProjectionFrame


class ProjectionInputError(ValueError):
    pass


class ProjectProjection:
    """One CGCS2000 three-degree CM grid per project; drawing X=E, Y=N."""

    def __init__(self, arp: Position):
        if not 73.5 <= arp.longitude_deg < 136.5:
            raise ProjectionInputError("ARP 经度须在 CGCS2000 三度带 CM75E—CM135E 范围内")
        zone = floor((arp.longitude_deg + 1.5) / 3)
        epsg = 4509 + zone
        crs = CRS.from_epsg(epsg)
        self.description = ProjectionFrame(
            id=f"EPSG:{epsg}", epsg=epsg, central_meridian_deg=zone * 3,
            proj_definition=crs.to_wkt(),
        )
        # 仅做所选椭球的投影正反算，不把现有资料自动进行基准转换。
        self.transformer = Transformer.from_crs(crs.geodetic_crs, crs, always_xy=True)

    def project(self, position: Position | GeographicPoint) -> XY:
        return self.transformer.transform(position.longitude_deg, position.latitude_deg, errcheck=True)

    def unproject(self, east_m: float, north_m: float) -> tuple[float, float]:
        return self.transformer.transform(
            east_m, north_m, direction=TransformDirection.INVERSE, errcheck=True,
        )
