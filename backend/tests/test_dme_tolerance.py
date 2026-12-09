import pytest
from fastapi.testclient import TestClient

from fpd.app import create_app
from fpd.model.data import Navaid, Position

URL = "/api/navaid-tolerances/dme-distance/calculate"


def add_station(workspace, facility_type):
    workspace.project.datasets.navaids.append(Navaid(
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
            workspace.project.datasets.navaids[0].facility_type = facility_type
            response = client.post(URL, json=inputs)
            assert response.status_code == 422
            assert "DME 或 VOR/DME" in response.json()["detail"]
        workspace.project.datasets.navaids[0].facility_type = "DME"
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
