from copy import deepcopy
from math import dist

import pytest
from fastapi.testclient import TestClient
from tests.table_fixtures import add_record

from fpd.app import create_app
from fpd.methods.nominal import NominalInputError, construct_turn
from fpd.model.data import Fix, Position


def test_angle_turn_is_tangent_mirrored_and_supports_a_full_circle():
    left = construct_turn((-1000, 0), (0, 0), 500, "left", angle_deg=90)
    right = construct_turn((-1000, 0), (0, 0), 500, "right", angle_deg=90)
    assert left.arc.center == pytest.approx((0, 500))
    assert left.turn_exit == pytest.approx((500, 500))
    assert right.turn_exit == pytest.approx((500, -500))
    assert left.arc.sweep_deg == -right.arc.sweep_deg == 90
    radius = tuple(a - b for a, b in zip(left.inbound.end, left.arc.center))
    inbound = tuple(a - b for a, b in zip(left.inbound.end, left.inbound.start))
    assert sum(a * b for a, b in zip(radius, inbound)) == pytest.approx(0, abs=1e-7)
    full = construct_turn((-1000, 0), (0, 0), 500, "right", angle_deg=360)
    assert full.turn_exit == pytest.approx((0, 0), abs=1e-10)
    assert full.arc.sweep_deg == -360


def test_exit_tangent_points_forward_and_inside_circle_is_rejected():
    for sign, direction in [(1, "left"), (-1, "right")]:
        turn = construct_turn((-1000, 0), (0, 0), 500, direction, exit_point=(500, sign * 1500))
        assert turn.turn_exit == pytest.approx((500, sign * 500))
        assert turn.arc.sweep_deg == pytest.approx(sign * 90)
        radial = tuple(a - b for a, b in zip(turn.turn_exit, turn.arc.center))
        outgoing = tuple(a - b for a, b in zip(turn.outbound.end, turn.outbound.start))
        assert sum(a * b for a, b in zip(radial, outgoing)) == pytest.approx(0, abs=1e-7)
        assert sign * (radial[0] * outgoing[1] - radial[1] * outgoing[0]) > 0
    with pytest.raises(NominalInputError, match="圆外"):
        construct_turn((-1000, 0), (0, 0), 500, "left", exit_point=(0, 500))
    with pytest.raises(NominalInputError, match="重合"):
        construct_turn((0, 0), (0, 0), 500, "left", angle_deg=90)


def test_create_update_failure_save_reopen_and_delete_keep_identity_and_source(workspace):
    add_record(workspace.project,
        Fix(
            id="turn",
            label="转弯点",
            position=Position(
                latitude_deg=0,
                longitude_deg=117.4,
                definition={"kind": "coordinate"},
            ),
        )
    )
    data_before = workspace.project.datasets.model_dump()
    inputs = {
        "name": "局部转弯",
        "start": {"kind": "fix", "id": "fix"},
        "turn_point": {"kind": "fix", "id": "turn"},
        "ias_kt": 205,
        "altitude_m": 2700,
        "isa_deviation_c": 15,
        "bank_deg": 25,
        "turn_direction": "left",
        "end": {"kind": "turn_angle", "angle_deg": 90},
    }
    with TestClient(create_app(workspace.project, workspace.file_path)) as client:
        url = "/api/nominal-turns"
        created = client.post(url, json=inputs)
        assert created.status_code == 200
        state = created.json()
        object_id = state["object"]["id"]
        assert state["object"]["result"]["performance"]["radius_m"] == pytest.approx(
            3353.9196074743
        )
        updated_inputs = {**inputs, "turn_direction": "right"}
        updated = client.put(f"{url}/{object_id}", json=updated_inputs).json()
        assert updated["object"]["id"] == object_id
        assert updated["object"]["result"]["geometry"]["arc"]["sweep_deg"] == -90
        assert len(workspace.project.nominal_turns) == 1
        before = client.get("/api/project").json()
        failed_inputs = deepcopy(updated_inputs)
        failed_inputs["start"] = failed_inputs["turn_point"]
        assert client.put(f"{url}/{object_id}", json=failed_inputs).status_code == 422
        assert client.post(url, json=failed_inputs).status_code == 422
        assert client.get("/api/project").json() == before
        assert client.put(f"{url}/missing", json=inputs).status_code == 404
        scene = client.get("/api/map").json()
        assert scene["nominal_tracks"] == [updated["map_track"]]
        assert updated["object"]["result"]["frame"] == scene["frame"]
        assert updated["map_track"]["coordinates"][0] == scene["fixes"][0]["xy"]
        assert updated["object"]["result"]["geometry"]["inbound"]["end"] == scene["fixes"][1]["xy"]
        end = updated["map_track"]["coordinates"][-1]
        assert dist(end, updated["object"]["result"]["geometry"]["turn_exit"]) < 1e-7
        assert client.post("/api/project/save", json={}).status_code == 200
        assert client.delete(f"{url}/{object_id}").status_code == 204
        assert workspace.project.nominal_turns == []
        restored = client.post("/api/project/open", json={"path": str(workspace.file_path)}).json()
        assert restored == before
        assert client.get("/api/map").json() == scene
        assert workspace.project.datasets.model_dump() == data_before
