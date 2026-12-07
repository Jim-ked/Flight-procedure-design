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
