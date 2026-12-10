import pytest
from fastapi.testclient import TestClient
from tests.table_fixtures import add_record, first_row

from fpd.app import create_app
from fpd.methods.navaid_tolerance import dme_slant_correction
from fpd.model.data import Navaid, Position

URL = "/api/navaid-tolerances/dme-distance/calculate"


def add_station(workspace, facility_type):
    add_record(workspace.project, Navaid(
        id="dme", ident="DME", name="测距台", facility_type=facility_type, facility_group="test",
        position=Position(latitude_deg=0, longitude_deg=117, definition={"kind": "coordinate"}),
    ))


@pytest.mark.parametrize("facility_type", ["DME", "VOR/DME"])
def test_dme_uses_explicit_slant_range_and_metric_constant_without_writing(workspace, facility_type):
    add_station(workspace, facility_type)
    inputs = {"station": {"kind": "navaid", "id": "dme"}, "slant_range_m": 18520}
    with TestClient(create_app(workspace.project, workspace.file_path)) as client:
        before = client.get("/api/project").json()
        scene = client.get("/api/map").json()
        # 10 NM = 18520 m；规章常量 460 m，因此应为 ±691.5 m，而非 ±694.5 m。
        response = client.post(URL, json=inputs)
        assert response.status_code == 200
        assert response.json() == {"inputs": inputs, "result": {
            "role": "distance_tolerance", "rule_id": "AC-97-FS-005R1:I-2-2:2.4.4",
            "tolerance_m": 691.5,
        }}
        # 只输出容差值；短距离不生成负半径，也不把容差截到输入距离。
        assert client.post(URL, json=inputs | {"slant_range_m": 100}).json()["result"]["tolerance_m"] == 461.25
        precise = 18520.123456789
        returned = client.post(URL, json=inputs | {"slant_range_m": precise}).json()
        assert returned["inputs"]["slant_range_m"] == precise
        assert returned["result"]["tolerance_m"] == pytest.approx(691.5015432098625, abs=1e-10)
        assert client.get("/api/project").json() == before
        assert client.get("/api/map").json() == scene
        assert not workspace.file_path.exists()


def test_dme_rejects_non_dme_identity_and_ambiguous_distance(workspace):
    add_station(workspace, "DME")
    inputs = {"station": {"kind": "navaid", "id": "dme"}, "slant_range_m": 18520}
    with TestClient(create_app(workspace.project, workspace.file_path)) as client:
        for facility_type in ["VOR", "NDB", "LOC"]:
            first_row(workspace.project, "navaids")["facility_type"] = facility_type
            response = client.post(URL, json=inputs)
            assert response.status_code == 422
            assert "DME 或 VOR/DME" in response.json()["detail"]
        first_row(workspace.project, "navaids")["facility_type"] = "DME"
        assert client.post(URL, json=inputs | {"station": {"kind": "navaid", "id": "missing"}}).status_code == 404
        assert client.post(URL, json=inputs | {"station": {"kind": "fix", "id": "fix"}}).status_code == 422
        for value in [0, -1, "NaN", "Infinity"]:
            assert client.post(URL, json=inputs | {"slant_range_m": value}).status_code == 422
        for payload in [
            {"station": inputs["station"], "grid_distance_m": 18520},
            inputs | {"target": {"kind": "fix", "id": "fix"}},
            inputs | {"tolerance_m": 100},
        ]:
            assert client.post(URL, json=payload).status_code == 422


def test_slant_correction_uses_height_difference_and_retains_small_correction():
    result = dme_slant_correction(5000, 4000, 1000)
    assert result.horizontal_range_m == 4000
    assert result.height_difference_m == 3000
    assert result.correction_m == 1000
    # 同时平移两个绝对标高不影响结果；航空器低于天线时保留负高度差。
    assert dme_slant_correction(5000, 7000, 4000).horizontal_range_m == 4000
    assert dme_slant_correction(5000, 1000, 4000).height_difference_m == -3000
    assert dme_slant_correction(5000, 1000, 4000).horizontal_range_m == 4000
    assert dme_slant_correction(5000, 1000, 1000).horizontal_range_m == 5000
    assert dme_slant_correction(5000, 6000, 1000).horizontal_range_m == 0
    assert dme_slant_correction(5000, 6000, 1000).correction_m == 5000
    assert dme_slant_correction(10000, 0.0001, 0).correction_m == pytest.approx(5e-13, rel=1e-12, abs=0)


def test_slant_api_reads_antenna_height_keeps_tolerance_on_slant_and_does_not_write(workspace):
    add_station(workspace, "VOR/DME")
    first_row(workspace.project, "navaids")["antenna_elevation_m"] = 1000
    workspace.project.airport.elevation_m = 900
    inputs = {"station": {"kind": "navaid", "id": "dme"},
              "slant_range_m": 5000, "aircraft_altitude_m": 4000}
    with TestClient(create_app(workspace.project, workspace.file_path)) as client:
        before = client.get("/api/project").json()
        scene = client.get("/api/map").json()
        response = client.post("/api/navaid-tolerances/dme-slant-correction/calculate", json=inputs)
        assert response.status_code == 200
        data = response.json()
        assert data["inputs"] == inputs
        assert data["correction"] == {"antenna_elevation_m": 1000, "height_difference_m": 3000,
                                      "horizontal_range_m": 4000, "correction_m": 1000}
        assert data["result"]["tolerance_m"] == 522.5  # 用斜距 5000 m，不用水平距离 4000 m。
        assert client.get("/api/project").json() == before
        assert client.get("/api/map").json() == scene
        assert not workspace.file_path.exists()


def test_slant_api_rejects_missing_antenna_height_and_impossible_triangle(workspace):
    add_station(workspace, "DME")
    workspace.project.airport.elevation_m = 1000
    url = "/api/navaid-tolerances/dme-slant-correction/calculate"
    inputs = {"station": {"kind": "navaid", "id": "dme"},
              "slant_range_m": 5000, "aircraft_altitude_m": 4000}
    with TestClient(create_app(workspace.project, workspace.file_path)) as client:
        response = client.post(url, json=inputs)
        assert response.status_code == 422
        assert "天线标高" in response.json()["detail"]
        assert client.post(URL, json={k: v for k, v in inputs.items() if k != "aircraft_altitude_m"}).status_code == 200
        first_row(workspace.project, "navaids")["antenna_elevation_m"] = 1000
        response = client.post(url, json=inputs | {"aircraft_altitude_m": 6001})
        assert response.status_code == 422
        assert "高度差" in response.json()["detail"]
        assert client.post(url, json={k: v for k, v in inputs.items() if k != "aircraft_altitude_m"}).status_code == 422
        assert client.post(url, json=inputs | {"antenna_elevation_m": 999}).status_code == 422
        assert client.post(url, json=inputs | {"station": {"kind": "fix", "id": "fix"}}).status_code == 422
        assert client.post(url, json=inputs | {"station": {"kind": "navaid", "id": "missing"}}).status_code == 404
        first_row(workspace.project, "navaids")["facility_type"] = "VOR"
        assert client.post(url, json=inputs).status_code == 422
