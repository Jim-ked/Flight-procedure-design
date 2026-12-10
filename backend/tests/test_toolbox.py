from math import degrees

import pytest
from fastapi.testclient import TestClient
from tests.table_fixtures import add_record

from fpd.app import create_app
from fpd.model.data import Fix, Position


def test_catalog_operations_resolve_to_real_openapi_contracts(workspace):
    with TestClient(create_app(workspace.project, workspace.file_path)) as client:
        groups = client.get("/api/tools").json()
        assert [len(group["tools"]) for group in groups] == [5, 7, 8, 3, 6]
        tools = [tool for group in groups for tool in group["tools"]]
        assert len({tool["id"] for tool in tools}) == 29
        schema = client.get("/openapi.json").json()
        methods = []
        for tool in tools:
            response = client.get("/api/tools/" + tool["id"])
            assert response.status_code == 200
            detail = response.json()
            if tool["status"] == "planned":
                assert tool["actions"] == []
                assert detail["operations"] == {}
            for action in tool["actions"]:
                methods.append(action["method_id"])
                for operation_id in action["operations"].values():
                    operation = detail["operations"][operation_id]
                    reference = schema
                    for part in operation["openapi_ref"].split("#/", 1)[1].split("/"):
                        reference = reference[part.replace("~1", "/").replace("~0", "~")]
                    assert reference["operationId"] == operation_id
                    assert "responses" in reference
                    if operation["http_method"] != "DELETE":
                        assert "requestBody" in reference
        assert len(methods) == len(set(methods)) == 13
        assert client.get("/api/tools/not-a-tool").status_code == 404


def test_coordinate_reference_roundtrip_keeps_precision_and_source_data(workspace):
    original = workspace.project.model_dump()
    with TestClient(create_app(workspace.project, workspace.file_path)) as client:
        zero = client.post("/api/coordinates/projection-forward", json={"position": {"kind": "airport"}})
        assert zero.status_code == 200
        assert zero.json()["xy"][0] > 500000
        assert zero.json()["xy"][1] == pytest.approx(0)
        source = {"kind": "coordinate", "longitude_deg": 117.456789123, "latitude_deg": 0.123456789}
        forward = client.post("/api/coordinates/projection-forward", json={"position": source}).json()
        inverse = client.post(
            "/api/coordinates/projection-inverse",
            json={
                "east_m": forward["xy"][0],
                "north_m": forward["xy"][1],
            },
        ).json()
        assert inverse["position"] == pytest.approx(
            {key: source[key] for key in ("latitude_deg", "longitude_deg")}, abs=1e-10
        )
        assert inverse["frame"] == forward["frame"]
        assert forward["frame"]["epsg"] == 4548
        assert client.get("/api/project").json() == original
        assert not workspace.file_path.exists()


def test_geodesic_uses_true_bearing_metres_and_explicit_zero_distance(workspace):
    with TestClient(create_app(workspace.project, workspace.file_path)) as client:
        origin = {"kind": "coordinate", "latitude_deg": 0, "longitude_deg": 0}
        response = client.post(
            "/api/coordinates/geodesic-direct",
            json={
                "origin": origin,
                "true_bearing_deg": 90,
                "distance_m": 1852,
            },
        )
        assert response.status_code == 200
        result = response.json()
        assert result["end"]["latitude_deg"] == pytest.approx(0, abs=1e-12)
        assert result["end"]["longitude_deg"] == pytest.approx(degrees(1852 / 6378137), abs=1e-12)
        reverse = client.post(
            "/api/coordinates/geodesic-inverse",
            json={
                "start": origin,
                "end": {"kind": "coordinate", **result["end"]},
            },
        ).json()
        assert reverse["true_bearing_deg"] == pytest.approx(90)
        assert reverse["distance_m"] == pytest.approx(1852, abs=1e-7)
        same = client.post(
            "/api/coordinates/geodesic-inverse", json={"start": origin, "end": origin}
        ).json()
        assert same["distance_m"] == 0
        assert same["true_bearing_deg"] is None
        assert (
            client.post(
                "/api/coordinates/projection-forward",
                json={"position": {"kind": "fix", "id": "missing"}},
            ).status_code
            == 404
        )
        assert (
            client.post(
                "/api/coordinates/projection-forward", json={"position": origin | {"latitude_deg": 95}}
            ).status_code
            == 422
        )


@pytest.mark.parametrize("kind", ["nominal", "spiral"])
def test_preview_does_not_replace_objects_or_save_and_matches_apply(workspace, kind):
    add_record(workspace.project,
        Fix(
            id="direction",
            label="方向点",
            position=Position(
                latitude_deg=0, longitude_deg=117.4, definition={"kind": "coordinate"}
            ),
        )
    )
    inputs = {
        "name": "计算样例",
        "start": {"kind": "fix", "id": "fix"},
        "ias_kt": 205,
        "altitude_m": 2700,
        "isa_deviation_c": 15,
        "bank_deg": 25,
        "turn_direction": "left",
    }
    if kind == "nominal":
        url = "/api/nominal-turns"
        inputs |= {
            "turn_point": {"kind": "fix", "id": "direction"},
            "end": {"kind": "turn_angle", "angle_deg": 90},
        }
        geometry_key = "geometry"
    else:
        url = "/api/wind-spirals"
        inputs |= {
            "direction_point": {"kind": "fix", "id": "direction"},
            "direction_mode": "start_edge",
            "wind_kt": 60,
            "offset_m": 0,
            "start_angle_deg": 0,
            "end_angle_deg": 180,
        }
        geometry_key = "curve"
    with TestClient(create_app(workspace.project, workspace.file_path)) as client:
        created = client.post(url + "?procedure_id=procedure", json=inputs).json()
        client.post("/api/project/save", json={})
        saved = workspace.file_path.read_bytes()
        before = client.get("/api/project").json()
        updated_inputs = inputs | {"bank_deg": 20}
        preview = client.post(url + "/preview", json=updated_inputs)
        assert preview.status_code == 200
        assert "object" not in preview.json()
        assert client.get("/api/project").json() == before
        assert workspace.file_path.read_bytes() == saved
        invalid = updated_inputs | {"start": {"kind": "fix", "id": "missing"}}
        assert client.post(url + "/preview", json=invalid).status_code == 404
        assert client.get("/api/project").json() == before
        applied = client.put(url + "/" + created["object"]["id"], json=updated_inputs).json()
        assert applied["object"]["id"] == created["object"]["id"]
        assert applied["object"]["procedure_id"] == "procedure"
        result = applied["object"]["result"]
        assert result[geometry_key] == preview.json()["result"][geometry_key]
        assert result["performance"] == preview.json()["result"]["performance"]
