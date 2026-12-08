from fastapi.testclient import TestClient

from fpd.app import create_app


def test_api_path_edit_save_and_reopen(workspace):
    with TestClient(create_app(workspace.project, workspace.file_path)) as client:
        url = "/api/procedures/procedure/paths/path"
        response = client.post(
            url + "/occurrences",
            json={"position_ref": {"kind": "fix", "id": "fix"}, "use": {"role": "IF"}},
        )
        assert response.status_code == 200
        occurrence_id = response.json()["path"]["occurrences"][0]["id"]
        assert client.post("/api/project/save", json={}).status_code == 200
        assert client.delete(url + "/occurrences/" + occurrence_id).status_code == 200
        assert (
            client.post("/api/project/open", json={"path": str(workspace.file_path)}).status_code
            == 200
        )
        restored = client.get(url).json()
        assert restored["path"]["occurrences"][0]["id"] == occurrence_id
        assert restored["point_uses"][0]["position_ref"] == {"kind": "fix", "id": "fix"}


def test_api_rejects_missing_reference_and_unknown_fields(workspace):
    with TestClient(create_app(workspace.project, workspace.file_path)) as client:
        url = "/api/procedures/procedure/paths/path/occurrences"
        response = client.post(
            url, json={"position_ref": {"kind": "fix", "id": "missing"}, "use": {"role": "IF"}}
        )
        assert response.status_code == 404
        assert client.post(url, json={"made_up_field": 1}).status_code == 422
        assert workspace.project.procedures[0].point_uses == []


def test_reference_existing_use_keeps_identity_and_remove_only_removes_occurrence(workspace):
    with TestClient(create_app(workspace.project, workspace.file_path)) as client:
        path_url = "/api/procedures/procedure/paths/path"
        first = client.post(
            path_url + "/occurrences",
            json={"position_ref": {"kind": "fix", "id": "fix"}, "use": {"role": "IF"}},
        ).json()
        use_id = first["point_uses"][0]["id"]
        client.put(
            f"/api/procedures/procedure/point-uses/{use_id}",
            json={"role": "FAF", "reporting": "compulsory"},
        )
        before = client.get("/api/project").json()
        referenced = client.post(
            path_url + "/occurrences", json={"point_use_id": use_id}
        ).json()
        occurrences = referenced["path"]["occurrences"]
        assert len(occurrences) == 2
        assert occurrences[0]["id"] != occurrences[1]["id"]
        assert occurrences[0]["anchor"] == occurrences[1]["anchor"]
        assert len(referenced["point_uses"]) == 1
        assert referenced["point_uses"][0]["role"] == "FAF"
        for occurrence in occurrences:
            client.delete(path_url + "/occurrences/" + occurrence["id"])
        after = client.get("/api/project").json()
        assert after["procedures"][0]["paths"][0]["occurrences"] == []
        assert after["procedures"][0]["point_uses"] == before["procedures"][0]["point_uses"]
        assert after["datasets"] == before["datasets"]


def test_point_use_reporting_edits_preserve_base_position_and_path_references(workspace):
    before_data = workspace.project.datasets.model_dump()
    with TestClient(create_app(workspace.project, workspace.file_path)) as client:
        path_url = "/api/procedures/procedure/paths/path"
        body = {
            "position_ref": {"kind": "fix", "id": "fix"},
            "use": {
                "role": "IF",
                "passing": "fly_by",
                "reporting": "compulsory",
                "annotation": "转弯点",
            },
        }
        first = client.post(path_url + "/occurrences", json=body).json()
        use_id = first["point_uses"][0]["id"]
        repeated = client.post(path_url + "/occurrences", json=body).json()
        assert len(repeated["point_uses"]) == 1
        body["use"]["reporting"] = "on_request"
        different = client.post(path_url + "/occurrences", json=body).json()
        assert len(different["point_uses"]) == 2
        url = f"/api/procedures/procedure/point-uses/{use_id}"
        updated = client.put(url, json=body["use"] | {"passing": "fly_over"})
        assert updated.status_code == 200
        point = updated.json()["map_points"][0]
        assert (point["passing"], point["reporting"], point["annotation"]) == (
            "fly_over",
            "on_request",
            "转弯点",
        )
        assert point["reference"] == body["position_ref"]
        assert client.get(path_url).json()["path"] == different["path"]
        assert client.get("/api/project").json()["datasets"] == before_data
        assert client.post("/api/project/save", json={}).status_code == 200
        restored = client.post("/api/project/open", json={"path": str(workspace.file_path)}).json()
        use = restored["procedures"][0]["point_uses"][0]
        assert (use["passing"], use["reporting"], use["annotation"]) == (
            "fly_over",
            "on_request",
            "转弯点",
        )
