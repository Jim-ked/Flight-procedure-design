"""Read business objects from authoritative project tables; never persist a second copy."""

from fpd.model.data import (
    Datasets,
    Fix,
    Navaid,
    Obstacle,
    Position,
    Runway,
    RunwayDirection,
    RunwayPosition,
)
from fpd.model.table import ProjectTable


def position(values: dict) -> Position:
    return Position(longitude_deg=values["longitude_deg"], latitude_deg=values["latitude_deg"],
                    definition={"kind": "coordinate"})


def business_data(tables: list[ProjectTable]) -> Datasets:
    data = Datasets(fixes=[], obstacles=[], navaids=[], runways=[])
    for table in tables:
        if table.category == "runways":
            data.runways.extend(runways(table))
            continue
        for row in table.records:
            v = row.values
            common = {"id": row.id, "position": position(v)}
            if table.category == "fixes":
                data.fixes.append(Fix(**common, label=v["name"]))
            elif table.category == "obstacles":
                data.obstacles.append(Obstacle(**common, ident=v["external_id"], name=v["name"],
                    top_elevation_m=v["top_elevation_m"], ground_elevation_m=v["ground_elevation_m"],
                    own_height_m=v["own_height_m"]))
            else:
                data.navaids.append(Navaid(**common, ident=v["ident"], name=v["name"],
                    facility_type=v["facility_type"], facility_group=table.name,
                    frequency=None if v["frequency"] is None else {"value": v["frequency"], "unit": v["frequency_unit"]},
                    channel=v["channel"], dme_antenna_elevation_m=v["antenna_elevation_m"]))
    return data


def runways(table: ProjectTable) -> list[Runway]:
    result = []
    for name in dict.fromkeys(row.values["runway"] for row in table.records):
        rows = [r.values for r in table.records if r.values["runway"] == name]
        positions = {v["position_id"]: RunwayPosition(id=v["position_id"], position=position(v),
                     elevation_m=v["elevation_m"]) for v in rows}
        directions = []
        for designator in dict.fromkeys(v["direction"] for v in rows):
            direction_rows = [v for v in rows if v["direction"] == designator]
            roles = {v["role"]: v["position_id"] for v in direction_rows}
            directions.append(RunwayDirection(id=designator, designator=designator,
                physical_end_id=roles.get("physical_end"), threshold_id=roles.get("threshold"),
                departure_end_id=roles.get("der"), true_bearing_deg=direction_rows[0]["true_bearing_deg"],
                magnetic_bearing_deg=direction_rows[0]["magnetic_bearing_deg"]))
        result.append(Runway(id=f"{table.id}/{name}", name=name, length_m=rows[0]["length_m"],
                            width_m=rows[0]["width_m"], positions=list(positions.values()), directions=directions))
    return result
