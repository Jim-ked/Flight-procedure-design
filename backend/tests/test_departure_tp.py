from math import degrees

import pytest
from fastapi.testclient import TestClient

from fpd.app import create_app
from fpd.model.data import Runway


@pytest.fixture
def tp_workspace(workspace):
    def position(ident, longitude, elevation):
        return {"id": ident, "elevation_m": elevation, "position": {
            "latitude_deg": 0, "longitude_deg": longitude,
            "definition": {"kind": "coordinate"},
        }}

    workspace.project.datasets.runways.append(Runway.model_validate({
        "id": "runway", "name": "09/27", "length_m": 2226.39, "width_m": 45,
        "positions": [position("west", 0, 900), position("east", 0.02, 950),
                      position("der-east", 0.025, 1000)],
        "directions": [
            {"id": "09", "designator": "09", "physical_end_id": "west",
             "threshold_id": "west", "departure_end_id": "der-east",
             "true_bearing_deg": 90, "magnetic_bearing_deg": 85},
            {"id": "27", "designator": "27", "physical_end_id": "east",
             "threshold_id": "east", "departure_end_id": "west",
             "true_bearing_deg": 270, "magnetic_bearing_deg": 265},
        ],
    }))
    return workspace


EQUATOR_TP_LONGITUDE = degrees(3484.848484848485 / 6378137.0)
URL = "/api/key-positions/departure-tp/preview"
INPUT = {"der": {"kind": "runway", "id": "runway", "direction_id": "09"},
         "turn_altitude_m": 1120}


def test_default_and_changed_gradient_use_der_height_without_writing(tp_workspace):
    # 按条款构造的算例：120 m 相对高减去 5 m 起算高，默认 3.3% 得到 3484.84848… m。
    tp_workspace.save()
    disk = tp_workspace.file_path.read_bytes()
    before = tp_workspace.project.model_dump()
    with TestClient(create_app(tp_workspace.project, tp_workspace.file_path)) as client:
        defaults = client.get("/api/key-positions/departure-tp/defaults").json()
        response = client.post(URL, json=INPUT)
        assert response.status_code == 200
        result = response.json()
        assert result["inputs"]["pdg_percent"] == defaults["pdg_percent"] == 3.3
        assert result["der_elevation_m"] == 1000
        assert result["initial_height_m"] == 5
        assert result["distance_m"] == pytest.approx(3484.848484848485, abs=1e-9)
        assert result["der_position"]["longitude_deg"] == 0.025
        assert result["true_bearing_deg"] == 90
        # 赤道上 WGS84 每经度长度独立解析预期；确认使用真方位并从明确 DER 起算。
        assert result["position"]["longitude_deg"] == pytest.approx(
            0.025 + EQUATOR_TP_LONGITUDE, abs=1e-11
        )
        assert result["position"]["latitude_deg"] == pytest.approx(0, abs=1e-12)
        changed = client.post(URL, json=INPUT | {"pdg_percent": 5}).json()
        assert changed["distance_m"] == pytest.approx(2300, abs=1e-9)
        assert changed["position"]["longitude_deg"] < result["position"]["longitude_deg"]
        assert changed["xy"] != result["xy"]
        assert client.get("/api/project").json() == before
    assert tp_workspace.file_path.read_bytes() == disk


def test_opposite_direction_uses_its_own_der(tp_workspace):
    with TestClient(create_app(tp_workspace.project)) as client:
        response = client.post(URL, json={
            "der": INPUT["der"] | {"direction_id": "27"}, "turn_altitude_m": 1020,
        })
        assert response.status_code == 200
        result = response.json()
        assert result["der_elevation_m"] == 900
        assert result["true_bearing_deg"] == 270
        assert result["position"]["longitude_deg"] == pytest.approx(
            -EQUATOR_TP_LONGITUDE, abs=1e-11
        )
        assert result["distance_m"] == pytest.approx(3484.848484848485, abs=1e-9)


def test_invalid_conditions_do_not_substitute_or_mutate_data(tp_workspace):
    with TestClient(create_app(tp_workspace.project)) as client:
        before = client.get("/api/project").json()
        for invalid in [INPUT | {"turn_altitude_m": 1119}, INPUT | {"pdg_percent": 0},
                        INPUT | {"pdg_percent": 3.2},
                        INPUT | {"der": INPUT["der"] | {"role": "threshold"}}]:
            assert client.post(URL, json=invalid).status_code == 422
        missing = INPUT | {"der": INPUT["der"] | {"direction_id": "missing"}}
        assert client.post(URL, json=missing).status_code == 404
        assert client.get("/api/project").json() == before
        direction = tp_workspace.project.datasets.runways[0].directions[0]
        direction.true_bearing_deg = 360
        assert client.post(URL, json=INPUT).status_code == 422
        direction.true_bearing_deg = 90
        tp_workspace.project.datasets.runways[0].positions[2].elevation_m = None
        before = client.get("/api/project").json()
        response = client.post(URL, json=INPUT)
        assert response.status_code == 422
        assert "DER 缺少标高" in response.json()["detail"]
        assert client.get("/api/project").json() == before
