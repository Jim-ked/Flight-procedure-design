from fpd.model.base import new_id
from fpd.model.data import Airport, Position
from fpd.model.project import Project
from fpd.model.table import Datum


def create_project(
    name: str, airport_name: str, icao: str, latitude_deg: float, longitude_deg: float,
    geographic_datum: Datum,
) -> Project:
    return Project(
        id=new_id(), name=name,
        airport=Airport(
            id=new_id(), name=airport_name, icao=icao,
            arp=Position(latitude_deg=latitude_deg, longitude_deg=longitude_deg,
                         definition={"kind": "coordinate"}),
        ),
        geographic_datum=geographic_datum,
    )
