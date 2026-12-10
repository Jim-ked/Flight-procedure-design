import json

from fpd.projects.storage import load_project, save_project
from fpd.projects.zwtn import import_zwtn


def test_import_keeps_catalog_points_separate_from_colocated_navaids(tmp_path):
    position = {"latitude_deg": 0, "longitude_deg": 117.34567891, "conversion": "format_only"}
    catalog_source = {"file": "zwtn-01w.pdf"}
    chart_source = {"file": "approach.pdf"}
    point = {
        "id": "SAME",
        "display_label": "SAME",
        "position": position,
        "sources": [catalog_source],
    }
    data = {
        "horizontal_datum": None,
        "vertical_datum": None,
        "airport": {
            "icao": "DEMO",
            "name": "导入算例",
            "arp": position,
            "elevation_m": 0,
            "magnetic_variation_deg_east": 0,
            "source": chart_source,
        },
        "fixes": [
            point,
            point | {"id": "LOCAL-COORD", "sources": [chart_source]},
            point
            | {
                "id": "LOCAL-POLAR",
                "sources": [chart_source],
                "position": position | {"conversion": "polar"},
            },
        ],
        "navaids": [
            {
                "id": "SAME",
                "ident": "SAME",
                "name": "同址台站",
                "type_as_published": "VOR/DME",
                "facility_group": "SAME",
                "position": position,
                "frequency_published": None,
                "channel": None,
                "dme_antenna_elevation_m": None,
                "source": chart_source,
            }
        ],
        "obstacles": [],
        "declared_distances": [],
        "runways": [
            {
                "id": "09/27",
                "length_m": 3000,
                "width_m": 45,
                "source": chart_source,
                "directions": [
                    {
                        "designator": designator,
                        "physical_end_position": position
                        | {
                            "longitude_deg": longitude,
                        },
                        "threshold_elevation_m": 0,
                        "true_bearing_deg": bearing,
                        "magnetic_bearing_deg": bearing,
                    }
                    for designator, longitude, bearing in [("09", 12.34, 90), ("27", 12.37, 270)]
                ],
            }
        ],
        "procedure_catalog": [
            {
                "id": "approach",
                "name": "样板进近",
                "charts": [{"runways": ["09"]}],
            }
        ],
        "procedure_sample": {
            "procedure_ref": "approach",
            "point_uses": [
                {
                    "point_ref": "SAME",
                    "role": "MAPt",
                    "altitude_m_published": None,
                    "max_ias_kt": None,
                }
            ],
            "paths": [{"id": "main", "ordered_point_refs": ["SAME"]}],
            "missed_approach": {
                "target_point_ref": "SAME",
                "target_altitude_m_published": 1000,
                "target_relation": "at_or_above",
                "max_ias_kt": None,
                "turn_trigger": {"altitude_m_published": 500},
            },
        },
    }
    directions = data["runways"][0]["directions"]
    for index, direction in enumerate(directions):
        opposite = directions[1 - index]
        direction["departure_end_ref"] = "THR:" + opposite["designator"]
        direction["threshold_position"] = direction["physical_end_position"]
        direction["departure_end_position"] = opposite["physical_end_position"]
        direction["departure_end_elevation_m"] = opposite["threshold_elevation_m"]
    source_path = tmp_path / "source.json"
    source_path.write_text(json.dumps(data), encoding="utf-8")
    project = import_zwtn(source_path, "WGS84")
    assert project.tables[0].records[0].values["external_id"] == "SAME"
    assert next(t for t in project.tables if t.category == 'navaids').records[0].values["external_id"] == "SAME"
    assert project.datasets.fixes[0].id != project.datasets.navaids[0].id
    fix, navaid = project.datasets.fixes[0], project.datasets.navaids[0]
    assert fix.position == navaid.position
    assert fix.position is not navaid.position
    assert fix.position.longitude_deg == position["longitude_deg"]
    assert project.procedures == []
    assert json.loads(source_path.read_text(encoding="utf-8")) == data
    project_path = tmp_path / "project.fpd.json"
    save_project(project, project_path)
    assert load_project(project_path) == project

    data['obstacles'] = [dict(ident='001', name='杆塔', position=position, published_elevation_m=1500,
        ground_elevation_m=None, own_height_m=None, source_group=group)
        for group in ['within_15km', '15_to_50km']]
    source_path.write_text(json.dumps(data), encoding='utf-8')
    grouped = import_zwtn(source_path, 'WGS84')
    obstacles = [table for table in grouped.tables if table.category == 'obstacles']
    assert [table.name for table in obstacles] == ['ZWTN 15 km 内障碍物', 'ZWTN 15–50 km 障碍物']
    assert len({table.records[0].id for table in obstacles}) == 2
    assert all(table.records[0].values['external_id'] == '001' for table in obstacles)
