from pyproj import CRS, Transformer

from fpd.model.data import Position
from fpd.model.map import XY, DisplayFrame


class LocalFrame:
    """Azimuthal equidistant local plane; original positions remain unchanged."""

    def __init__(self, origin: Position, frame_id: str = "arp-aeqd"):
        definition = (
            f"+proj=aeqd +lat_0={origin.latitude_deg} +lon_0={origin.longitude_deg} "
            "+datum=WGS84 +units=m +no_defs +type=crs"
        )
        self.description = DisplayFrame(id=frame_id, proj_definition=definition)
        self.transformer = Transformer.from_crs(
            CRS.from_epsg(4326), CRS.from_user_input(definition), always_xy=True
        )

    def project(self, position: Position) -> XY:
        return self.transformer.transform(
            position.longitude_deg, position.latitude_deg, errcheck=True
        )
