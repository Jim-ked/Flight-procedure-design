from functools import lru_cache

from pyproj import CRS, Transformer
from pyproj.database import query_crs_info
from pyproj.enums import PJType

from fpd.spatial.project_projection import ProjectionInputError

DATUM_EPSG = {'WGS84': 4326, 'CGCS2000': 4490, 'Beijing1954': 4214}


@lru_cache
def projection_options(datum):
    prefix = {'WGS84': 'WGS 84 / UTM zone ', 'CGCS2000': 'CGCS2000 /', 'Beijing1954': 'Beijing 1954 /'}[datum]
    return [{'epsg': int(info.code), 'name': info.name} for info in query_crs_info(auth_name='EPSG', pj_types=[PJType.PROJECTED_CRS])
            if info.name.startswith(prefix)]


class ChartProjection:
    def __init__(self, datum, epsg):
        if epsg not in {item['epsg'] for item in projection_options(datum)}:
            raise ProjectionInputError('请选择与项目地理基准一致的投影坐标系')
        crs = CRS.from_epsg(epsg)
        if crs.geodetic_crs.to_epsg() != DATUM_EPSG[datum] or any(axis.unit_name != 'metre' for axis in crs.axis_info):
            raise ProjectionInputError('本步只支持同基准、米制投影，不执行基准转换')
        self.frame = {'id': f'EPSG:{epsg}', 'epsg': epsg, 'name': crs.name, 'unit': 'm'}
        self.transformer = Transformer.from_crs(crs.geodetic_crs, crs, always_xy=True)

    def project(self, longitude, latitude):
        return self.transformer.transform(longitude, latitude, errcheck=True)
