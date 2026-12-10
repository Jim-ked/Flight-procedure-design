from math import atan2, degrees, dist

import pytest
from fastapi.testclient import TestClient
from tests.table_fixtures import add_record, first_row

from fpd.app import create_app
from fpd.methods.navaid_tolerance import NavaidToleranceInputError, vor_dme_homing_fix
from fpd.model.data import Navaid, Position

URL = "/api/navaid-tolerances/vor-dme-homing-fix/preview"


def test_homing_fix_uses_rule_radii_and_analytic_intersections():
    result = vor_dme_homing_fix(4000, 522.5)
    assert result.coordinate_space == "station_radial_local_m"
    assert result.system_accuracy_deg == 5.2
    assert result.reference_axis.start == (0, 0)
    assert result.reference_axis.end == (4522.5, 0)
    assert result.points.nominal == (4000, 0)
    for arc, radius in [(result.inner_arc, 3477.5), (result.nominal_arc, 4000), (result.outer_arc, 4522.5)]:
        assert arc.radius_m == radius
        assert arc.center == (0, 0)
        assert arc.start_angle_deg == -5.2
        assert arc.sweep_deg == 10.4
    for side, sign in [("left", 1), ("right", -1)]:
        radial = getattr(result, side + "_radial")
        for boundary, radius in [("inner", 3477.5), ("outer", 4522.5)]:
            point = getattr(result.points, f"{side}_{boundary}")
            assert dist((0, 0), point) == pytest.approx(radius, abs=1e-10)
            assert degrees(atan2(point[1], point[0])) == pytest.approx(sign * 5.2)
            assert point[0] * radial.end[1] - point[1] * radial.end[0] == pytest.approx(0, abs=1e-8)
        assert radial.end == getattr(result.points, side + "_outer")
    for distance in [0, 522.5, 500]:
        with pytest.raises(NavaidToleranceInputError, match="大于 DME 容差"):
            vor_dme_homing_fix(distance, 522.5)


def test_homing_fix_resolves_station_and_keeps_project_scene_and_file_unchanged(workspace):
    station = Navaid(id="vor-dme", ident="TEST", name="算例台", facility_type="VOR/DME",
                    facility_group="test", dme_antenna_elevation_m=1000,
                    position=Position(latitude_deg=37, longitude_deg=117, definition={"kind": "coordinate"}))
    add_record(workspace.project, station)
    inputs = {"station": {"kind": "navaid", "id": "vor-dme"},
              "slant_range_m": 5000, "aircraft_altitude_m": 4000}
    with TestClient(create_app(workspace.project, workspace.file_path)) as client:
        before, scene = client.get("/api/project").json(), client.get("/api/map").json()
        response = client.post(URL, json=inputs)
        assert response.status_code == 200
        data = response.json()
        assert data["inputs"] == inputs
        assert data["correction"]["horizontal_range_m"] == 4000
        assert data["distance_tolerance"]["tolerance_m"] == 522.5
        assert data["result"]["inner_arc"]["radius_m"] == 3477.5
        assert data["result"]["outer_arc"]["radius_m"] == 4522.5
        assert client.get("/api/project").json() == before
        assert client.get("/api/map").json() == scene
        assert not workspace.file_path.exists()
        for facility_type in ["DME", "VOR", "NDB", "LOC"]:
            first_row(workspace.project, "navaids")["facility_type"] = facility_type
            assert client.post(URL, json=inputs).status_code == 422
        first_row(workspace.project, "navaids")["facility_type"] = "VOR/DME"
        first_row(workspace.project, "navaids")["antenna_elevation_m"] = None
        assert client.post(URL, json=inputs).status_code == 422
        first_row(workspace.project, "navaids")["antenna_elevation_m"] = 1000
        for altitude in [6000, 6001]:
            assert client.post(URL, json=inputs | {"aircraft_altitude_m": altitude}).status_code == 422
        assert client.post(URL, json=inputs | {"slant_range_m": 100, "aircraft_altitude_m": 1000}).status_code == 422
        assert client.post(URL, json=inputs | {"provides_track_guidance": False}).status_code == 422
        assert client.post(URL, json=inputs | {"station": {"kind": "fix", "id": "fix"}}).status_code == 422
        assert client.post(URL, json=inputs | {"station": {"kind": "navaid", "id": "missing"}}).status_code == 404
