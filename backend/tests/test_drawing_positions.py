import pytest
from fastapi.testclient import TestClient

from fpd.app import create_app


@pytest.mark.parametrize("tool", ["nominal-turns", "wind-spirals"])
def test_drawing_positions_keep_grid_precision_and_do_not_register_points(workspace, tool):
    # Off-grid decimals make an unintended lon/lat round trip or UI rounding observable.
    start = {"kind": "grid_point", "xy": [538400.123456789, 4100200.987654321]}
    second = {"kind": "grid_point", "xy": [539400.123456789, 4100200.987654321]}
    inputs = {
        "name": "图面构造", "start": start, "ias_kt": 180,
        "altitude_m": 1000, "isa_deviation_c": 0, "bank_deg": 25,
        "turn_direction": "left",
    }
    if tool == "nominal-turns":
        inputs |= {"turn_point": second, "end": {"kind": "turn_angle", "angle_deg": 90}}
    else:
        inputs |= {
            "direction_point": second, "direction_mode": "start_edge", "wind_kt": 20,
            "offset_m": 0, "start_angle_deg": 0, "end_angle_deg": 180,
        }
    with TestClient(create_app(workspace.project, workspace.file_path)) as client:
        before = client.get("/api/project").json()
        url = f"/api/{tool}"
        preview = client.post(url + "/preview", json=inputs)
        assert preview.status_code == 200, preview.text
        assert client.get("/api/project").json() == before
        response = client.post(url, json=inputs)
        assert response.status_code == 200, response.text
        obj = response.json()["object"]
        assert obj["inputs"]["start"] == start
        assert obj["result"] == preview.json()["result"]
        if tool == "nominal-turns":
            assert obj["result"]["geometry"]["inbound"]["start"] == start["xy"]
            assert obj["result"]["geometry"]["inbound"]["end"] == second["xy"]
        else:
            center = obj["result"]["curve"]["center"]
            radius = obj["result"]["performance"]["radius_m"]
            assert center == pytest.approx(
                [start["xy"][0] + radius, start["xy"][1]], rel=0, abs=1e-8,
            )

        # Existing data references and drawing positions can be used together.
        inputs["start"] = {"kind": "fix", "id": "fix"}
        updated = client.put(f"{url}/{obj['id']}", json=inputs)
        assert updated.status_code == 200, updated.text
        saved = client.get("/api/project").json()
        assert saved["datasets"] == before["datasets"]
        assert saved["charts"] == before["charts"]
        assert client.post("/api/project/save", json={}).status_code == 200
        assert client.delete(f"{url}/{obj['id']}").status_code == 204
        restored = client.post("/api/project/open", json={"path": str(workspace.file_path)})
        assert restored.json() == saved


def test_nominal_exit_point_accepts_a_drawing_position(workspace):
    with TestClient(create_app(workspace.project, workspace.file_path)) as client:
        exit_xy = [540000.123456789, 4108000.987654321]
        response = client.post("/api/nominal-turns/preview", json={
            "name": "连接出口", "ias_kt": 180, "altitude_m": 1000,
            "isa_deviation_c": 0, "bank_deg": 25, "turn_direction": "left",
            "start": {"kind": "grid_point", "xy": [538000, 4100000]},
            "turn_point": {"kind": "grid_point", "xy": [539000, 4100000]},
            "end": {"kind": "exit_point", "exit_point": {"kind": "grid_point", "xy": exit_xy}},
        })
        assert response.status_code == 200, response.text
        assert response.json()["result"]["geometry"]["outbound"]["end"] == exit_xy
