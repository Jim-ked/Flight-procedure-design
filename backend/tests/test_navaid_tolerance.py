from math import atan2, degrees, dist

import pytest
from fastapi.testclient import TestClient

from fpd.app import create_app
from fpd.methods.navaid_tolerance import vor_angular_tolerance
from fpd.model.data import Navaid, Position

URL = "/api/navaid-tolerances/vor-angular/preview"


@pytest.mark.parametrize("guidance,accuracy", [(True, 5.2), (False, 4.5)])
def test_vor_boundaries_keep_radius_side_and_project_coordinate_offset(guidance, accuracy):
    station = (500000, 4100000)
    for target in [(510000, 4100000), (500000, 4110000), (490000, 4090000)]:
        result = vor_angular_tolerance(station, target, guidance)
        assert result.system_accuracy_deg == accuracy
        assert result.reference_axis.start == station
        assert result.reference_axis.end == target
        axis = (target[0] - station[0], target[1] - station[1])
        for boundary, angle in [(result.left_boundary, accuracy), (result.right_boundary, -accuracy)]:
            assert boundary.start == station
            assert dist(station, boundary.end) == pytest.approx(dist(station, target), rel=0, abs=1e-8)
            vector = (boundary.end[0] - station[0], boundary.end[1] - station[1])
            cross = axis[0] * vector[1] - axis[1] * vector[0]
            dot = axis[0] * vector[0] + axis[1] * vector[1]
            assert degrees(atan2(cross, dot)) == pytest.approx(angle, rel=0, abs=1e-10)


def add_station(workspace):
    workspace.project.datasets.navaids.append(Navaid(
        id="vor", ident="VOR", name="算例台", facility_type="VOR/DME", facility_group="vor",
        position=Position(latitude_deg=0, longitude_deg=117, definition={"kind": "coordinate"}),
    ))


def test_preview_resolves_navaid_and_chart_point_without_writing(workspace):
    add_station(workspace)
    with TestClient(create_app(workspace.project, workspace.file_path)) as client:
        chart = client.post("/api/charts", json={"name": "算例航图"}).json()
        chart_id = chart["id"]
        adopted = client.post(f"/api/charts/{chart_id}/points/adopt", json={
            "position_refs": [{"kind": "fix", "id": "fix"}],
        }).json()
        point_id = adopted[0]["point"]["id"]
        before = workspace.project.model_dump()
        inputs = {"station": {"kind": "navaid", "id": "vor"},
                  "target": {"kind": "chart_point", "chart_id": chart_id, "point_id": point_id},
                  "provides_track_guidance": True}
        response = client.post(URL, json=inputs)
        assert response.status_code == 200
        preview = response.json()
        scene = client.get("/api/map").json()
        assert preview["inputs"] == inputs
        assert preview["frame"] == scene["frame"]
        assert preview["result"]["reference_axis"] == {
            "start": scene["navaids"][0]["xy"], "end": scene["fixes"][0]["xy"],
        }
        inputs["target"] = {"kind": "fix", "id": "fix"}
        assert client.post(URL, json=inputs).json()["result"] == preview["result"]
        assert workspace.project.model_dump() == before
        assert not workspace.file_path.exists()


def test_preview_rejects_wrong_facility_point_identity_and_missing_direction(workspace):
    add_station(workspace)
    with TestClient(create_app(workspace.project, workspace.file_path)) as client:
        inputs = {"station": {"kind": "navaid", "id": "vor"},
                  "target": {"kind": "fix", "id": "fix"}, "provides_track_guidance": False}
        for facility_type in ["DME", "LOC", "NDB", "LMM"]:
            workspace.project.datasets.navaids[0].facility_type = facility_type
            response = client.post(URL, json=inputs)
            assert response.status_code == 422
            assert "只接受 VOR" in response.json()["detail"]
        workspace.project.datasets.navaids[0].facility_type = "VOR"
        assert client.post(URL, json=inputs).json()["result"]["system_accuracy_deg"] == 4.5
        assert client.post(URL, json={**inputs, "target": inputs["station"]}).status_code == 422
        assert client.post(URL, json={**inputs, "station": {"kind": "fix", "id": "vor"}}).status_code == 422
        assert client.post(URL, json={**inputs, "station": {"kind": "navaid", "id": "absent"}}).status_code == 404
        del inputs["provides_track_guidance"]
        assert client.post(URL, json=inputs).status_code == 422
