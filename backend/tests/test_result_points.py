import pytest
from fastapi.testclient import TestClient
from pyproj import Transformer

from fpd.app import create_app
from fpd.model.data import Fix, Position
from fpd.model.procedure import Procedure, ProcedurePath


@pytest.fixture
def turn_input(workspace):
    workspace.project.datasets.fixes.extend(
        [
            Fix(
                id="turn",
                label="转弯点",
                position=Position(
                    latitude_deg=0,
                    longitude_deg=12.4,
                    definition={"kind": "coordinate"},
                ),
            ),
            Fix(
                id="destination",
                label="出航目标",
                position=Position(
                    latitude_deg=0.1,
                    longitude_deg=12.5,
                    definition={"kind": "coordinate"},
                ),
            ),
        ]
    )
    return {
        "name": "结果点算例",
        "start": {"kind": "fix", "id": "fix"},
        "turn_point": {"kind": "fix", "id": "turn"},
        "ias_kt": 205,
        "altitude_m": 2700,
        "isa_deviation_c": 15,
        "bank_deg": 25,
        "turn_direction": "left",
        "end": {"kind": "turn_angle", "angle_deg": 90},
    }


def test_result_point_follows_source_update_and_can_be_released(workspace, turn_input):
    base_data = workspace.project.datasets.model_dump()
    with TestClient(create_app(workspace.project, workspace.file_path)) as client:
        created = client.post("/api/nominal-turns", json=turn_input).json()
        turn_id = created["object"]["id"]
        turn_url = f"/api/nominal-turns/{turn_id}"
        reference = {"kind": "result", "object_id": turn_id, "part_key": "turn_exit"}
        path_url = "/api/procedures/procedure/paths/path"
        body = {"position_ref": reference, "use": {"role": "waypoint"}}
        added = client.post(path_url + "/occurrences", json=body)
        assert added.status_code == 200
        use = added.json()["point_uses"][0]
        assert use["position_ref"] == reference
        use_url = f"/api/procedures/procedure/point-uses/{use['id']}"
        repeated = client.post(path_url + "/occurrences", json=body).json()
        assert repeated["point_uses"] == [use]
        before_xy = repeated["map_points"][0]["xy"]
        updated_input = turn_input | {
            "name": "已更新",
            "end": {
                "kind": "exit_point",
                "exit_point": {"kind": "fix", "id": "destination"},
            },
        }
        response = client.put(turn_url, json=updated_input)
        assert response.status_code == 200
        state = response.json()
        points = state["procedure_points"]["procedure"]
        assert points[0]["xy"] != before_xy
        assert points[0]["reference"] == reference
        scene = client.get("/api/map").json()
        assert points == scene["procedure_points"]["procedure"]
        local = state["object"]["result"]
        to_local = Transformer.from_crs(
            scene["frame"]["proj_definition"],
            local["frame"]["proj_definition"],
            always_xy=True,
        )
        resolved = to_local.transform(*points[0]["xy"])
        assert resolved == pytest.approx(local["geometry"]["turn_exit"], abs=1e-7)
        assert resolved != pytest.approx(local["geometry"]["outbound"]["end"], abs=1e-7)
        assert client.get(path_url).json()["path"] == repeated["path"]
        before = client.get("/api/project").json()
        assert client.delete(turn_url).status_code == 409
        assert client.delete(use_url).status_code == 409
        failed = client.put(turn_url, json=updated_input | {"start": turn_input["turn_point"]})
        assert failed.status_code == 422
        assert client.get("/api/project").json() == before
        assert client.post("/api/project/save", json={}).status_code == 200
        restored = client.post("/api/project/open", json={"path": str(workspace.file_path)})
        assert restored.json() == before
        assert client.get("/api/map").json() == scene
        for occurrence in repeated["path"]["occurrences"]:
            assert client.delete(path_url + "/occurrences/" + occurrence["id"]).status_code == 200
        assert client.delete(turn_url).status_code == 409
        assert client.delete(use_url).status_code == 204
        assert client.delete(turn_url).status_code == 204
        after = client.get("/api/project").json()
        assert after["datasets"] == base_data
        assert after["procedures"][0]["point_uses"] == []
        assert client.get("/api/map").json()["procedure_points"]["procedure"] == []


def test_result_reference_scope_and_parts_are_explicit(workspace, turn_input):
    workspace.project.procedures.append(
        Procedure(
            id="other",
            name="另一程序",
            kind="approach",
            paths=[ProcedurePath(id="other-path", name="路径", purpose="main")],
        )
    )
    with TestClient(create_app(workspace.project, workspace.file_path)) as client:
        turn = client.post("/api/nominal-turns?procedure_id=procedure", json=turn_input).json()[
            "object"
        ]
        reference = {"kind": "result", "object_id": turn["id"], "part_key": "turn_exit"}
        body = {"position_ref": reference, "use": {"role": "waypoint"}}
        own_url = "/api/procedures/procedure/paths/path/occurrences"
        assert client.post(own_url, json=body).status_code == 200
        before = client.get("/api/project").json()
        other_url = "/api/procedures/other/paths/other-path/occurrences"
        assert client.post(other_url, json=body).status_code == 422
        for changed, status in [({"object_id": "missing"}, 404), ({"part_key": "sample-3"}, 422)]:
            response = client.post(own_url, json=body | {"position_ref": reference | changed})
            assert response.status_code == status
        assert (
            client.post("/api/nominal-turns", json=turn_input | {"start": reference}).status_code
            == 422
        )
        assert client.get("/api/project").json() == before
