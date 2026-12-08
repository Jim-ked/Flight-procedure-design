import pytest
from fastapi.testclient import TestClient

from fpd.app import create_app
from fpd.model.data import Fix, Position


@pytest.mark.parametrize("kind", ["nominal-turns", "wind-spirals"])
def test_result_owner_survives_update_and_reload(workspace, kind):
    workspace.project.datasets.fixes.append(
        Fix(
            id="second",
            label="第二点",
            position=Position(
                latitude_deg=0,
                longitude_deg=12.4,
                definition={"kind": "coordinate"},
            ),
        )
    )
    inputs = {
        "name": "程序构造",
        "start": {"kind": "fix", "id": "fix"},
        "ias_kt": 205,
        "altitude_m": 2700,
        "isa_deviation_c": 15,
        "bank_deg": 25,
        "turn_direction": "left",
    }
    if kind == "nominal-turns":
        inputs |= {
            "turn_point": {"kind": "fix", "id": "second"},
            "end": {"kind": "turn_angle", "angle_deg": 90},
        }
    else:
        inputs |= {
            "direction_point": {"kind": "fix", "id": "second"},
            "wind_kt": 60,
            "offset_m": 0,
            "start_angle_deg": 0,
            "end_angle_deg": 180,
        }
    collection = "nominal_turns" if kind == "nominal-turns" else "wind_spirals"
    with TestClient(create_app(workspace.project, workspace.file_path)) as client:
        url = f"/api/{kind}"
        assert client.post(url + "?procedure_id=missing", json=inputs).status_code == 404
        assert client.get("/api/project").json()[collection] == []
        created = client.post(url + "?procedure_id=procedure", json=inputs).json()["object"]
        assert created["procedure_id"] == "procedure"
        updated = client.put(url + "/" + created["id"], json=inputs | {"name": "更新"}).json()[
            "object"
        ]
        assert updated["procedure_id"] == "procedure"
        assert client.post(url, json=inputs).json()["object"]["procedure_id"] is None
        client.post("/api/project/save", json={})
        restored = client.post("/api/project/open", json={"path": str(workspace.file_path)}).json()
        assert restored[collection][0] == updated


def test_view_settings_and_procedure_points_do_not_copy_or_change_source_data(workspace):
    with TestClient(create_app(workspace.project, workspace.file_path)) as client:
        before = client.get("/api/project").json()["datasets"]
        reference = {"kind": "fix", "id": "fix"}
        state = client.post(
            "/api/procedures/procedure/paths/path/occurrences",
            json={
                "position_ref": reference,
                "use": {"role": "IF"},
            },
        ).json()
        assert state["map_points"][0]["reference"] == reference
        assert state["map_points"][0]["id"] == state["point_uses"][0]["id"]
        assert client.get("/api/map").json()["procedure_points"]["procedure"] == state["map_points"]
        views = {
            "project": {
                "layers": {"fixes": {"visible": False, "labels": True, "color": "#112233"}},
                "camera": {"center": [100, 200], "resolution": 20},
            },
            "procedure": {
                "layers": {"fixes": {"visible": True, "labels": False, "color": "#445566"}},
                "camera": {"center": [300, 400], "resolution": 5},
            },
        }
        assert client.put("/api/project/map-views", json=views).json() == views
        assert (
            client.put("/api/project/map-views", json={"missing": views["project"]}).status_code
            == 404
        )
        client.post("/api/project/save", json={})
        restored = client.post("/api/project/open", json={"path": str(workspace.file_path)}).json()
        assert restored["map_views"] == views
        assert restored["datasets"] == before
