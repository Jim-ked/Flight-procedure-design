"""读取已整理的 ZWTN JSON；不识别其他文件格式，不重新换算坐标。"""

import json
from pathlib import Path

from fpd.model.base import new_id
from fpd.model.data import (
    Airport,
    Datasets,
    Fix,
    Navaid,
    Obstacle,
    Position,
    Runway,
    RunwayDirection,
    RunwayPosition,
)
from fpd.model.project import Project


def _published(row: dict, *used_fields: str) -> dict:
    return {key: value for key, value in row.items() if key not in used_fields}


def _position(row: dict) -> Position:
    kind = {
        "format_only": "coordinate",
        "polar": "polar",
        "bearing_distance_intersection": "bearing_distance_intersection",
        "runway_relative_geometry": "relative",
    }[row["conversion"]]
    return Position(
        latitude_deg=row["latitude_deg"],
        longitude_deg=row["longitude_deg"],
        definition={"kind": kind, **row.get("derivation", {})},
        published=_published(row, "latitude_deg", "longitude_deg", "conversion", "derivation"),
    )


def _runway(row: dict, declared_distances: list[dict]) -> Runway:
    positions = []
    directions = []
    for index, direction in enumerate(row["directions"]):
        own_end = f"end-{index + 1}"
        other_end = f"end-{2 - index}"
        # 此数据集已经确认入口与物理端重合，DER 为相反端；不推测其他跑道情形。
        positions.append(
            RunwayPosition(
                id=own_end,
                position=_position(direction["physical_end_position"]),
                elevation_m=direction["threshold_elevation_m"],
            )
        )
        directions.append(
            RunwayDirection(
                id=f"dir-{index + 1}",
                designator=direction["designator"],
                physical_end_id=own_end,
                threshold_id=own_end,
                departure_end_id=other_end,
                true_bearing_deg=direction["true_bearing_deg"],
                magnetic_bearing_deg=direction["magnetic_bearing_deg"],
                published=_published(
                    direction,
                    "designator",
                    "physical_end_position",
                    "threshold_position",
                    "departure_end_position",
                    "threshold_elevation_m",
                    "departure_end_elevation_m",
                    "departure_end_ref",
                    "true_bearing_deg",
                    "magnetic_bearing_deg",
                ),
            )
        )
    designators = {direction.designator for direction in directions}
    return Runway(
        id=row["id"],
        name=row["id"],
        length_m=row["length_m"],
        width_m=row["width_m"],
        positions=positions,
        directions=directions,
        sources=[row["source"]],
        published={
            "declared_distances": [
                entry for entry in declared_distances if entry["designator"] in designators
            ]
        },
    )


def import_zwtn(path: Path) -> Project:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    airport = data["airport"]
    runways = [_runway(row, data["declared_distances"]) for row in data["runways"]]
    return Project(
        id=new_id(),
        name=f"{airport['icao']} 开发工程",
        airport=Airport(
            id=airport["icao"],
            icao=airport["icao"],
            name=airport["name"],
            arp=_position(airport["arp"]),
            elevation_m=airport["elevation_m"],
            magnetic_variation_deg_east=airport["magnetic_variation_deg_east"],
            source_horizontal_datum=data["horizontal_datum"],
            source_vertical_datum=data["vertical_datum"],
            sources=[airport["source"]],
            published=_published(
                airport,
                "icao",
                "name",
                "arp",
                "elevation_m",
                "magnetic_variation_deg_east",
                "source",
            ),
        ),
        datasets=Datasets(
            fixes=[
                Fix(
                    id=row["id"],
                    label=row["display_label"],
                    position=_position(row["position"]),
                    sources=row["sources"],
                    published=_published(row, "id", "display_label", "position", "sources"),
                )
                for row in data["fixes"]
                if any(source["file"] == "zwtn-01w.pdf" for source in row["sources"])
            ],
            obstacles=[
                Obstacle(
                    id=row["ident"],
                    ident=row["ident"],
                    name=row["name"],
                    position=_position(row["position"]),
                    top_elevation_m=row["published_elevation_m"],
                    ground_elevation_m=row["ground_elevation_m"],
                    own_height_m=row["own_height_m"],
                    sources=[row["source"]],
                    published=_published(
                        row,
                        "ident",
                        "name",
                        "position",
                        "published_elevation_m",
                        "ground_elevation_m",
                        "own_height_m",
                        "source",
                    ),
                )
                for row in data["obstacles"]
            ],
            navaids=[
                Navaid(
                    id=row["id"],
                    ident=row["ident"],
                    name=row["name"],
                    facility_type=row["type_as_published"],
                    facility_group=row["facility_group"],
                    position=_position(row["position"]),
                    frequency=row["frequency_published"],
                    channel=row["channel"],
                    dme_antenna_elevation_m=row["dme_antenna_elevation_m"],
                    sources=[row["source"]],
                    published=_published(
                        row,
                        "id",
                        "ident",
                        "name",
                        "type_as_published",
                        "facility_group",
                        "position",
                        "frequency_published",
                        "channel",
                        "dme_antenna_elevation_m",
                        "source",
                    ),
                )
                for row in data["navaids"]
            ],
            runways=runways,
        ),
    )
