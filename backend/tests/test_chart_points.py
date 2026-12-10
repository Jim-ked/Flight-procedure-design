from fastapi.testclient import TestClient
from tests.table_fixtures import add_record

from fpd.app import create_app
from fpd.model.data import Navaid


def test_batch_adoption_keeps_identity_and_chart_properties(workspace):
    # 同址、同 ID 的点与台依然是两个基础对象；两张航图的采用也互不干扰。
    add_record(workspace.project, Navaid(
        id="navaid", ident="FIX", name="同址台", facility_type="VOR", facility_group="VOR",
        position=workspace.project.datasets.fixes[0].position,
    ))
    before = workspace.project.model_dump()
    with TestClient(create_app(workspace.project, workspace.file_path)) as client:
        charts = [client.post("/api/charts", json={"name": name}).json() for name in ("图甲", "图乙")]
        url = f"/api/charts/{charts[0]['id']}/points"
        other = f"/api/charts/{charts[1]['id']}/points"
        references = [{"kind": "fix", "id": "fix"}, {"kind": "navaid", "id": "navaid"}]
        selected = client.post(url + "/adopt", json={"position_refs": references * 2}).json()
        ids = [row["point"]["id"] for row in selected]
        assert len(set(ids)) == 2
        assert selected[0]["position"] == selected[1]["position"]
        assert all(row["point"]["role"] == "" for row in selected)
        client.patch(url, json={"point_ids": [ids[0]], "changes": {
            "role": "IAF", "passing": "fly_over", "constraints": {"max_ias_kt": 205},
        }})
        edited = client.patch(url, json={"point_ids": ids, "changes": {
            "reporting": "compulsory", "constraints": {"altitude": {"value_m": 1500, "relation": "at"}},
        }}).json()
        assert [row["point"]["role"] for row in edited] == ["IAF", ""]
        assert edited[0]["point"]["passing"] == "fly_over"
        assert edited[0]["point"]["constraints"]["max_ias_kt"] == 205
        assert edited[1]["point"]["constraints"]["max_ias_kt"] is None
        repeated = client.post(url + "/adopt", json={"position_refs": references}).json()
        assert repeated == edited
        independent = client.post(other + "/adopt", json={"position_refs": references}).json()
        assert independent[0]["point"]["id"] != ids[0]
        assert independent[0]["point"]["role"] == ""
        cleared = client.patch(url, json={"point_ids": [ids[0]], "changes": {
            "passing": None, "constraints": {"altitude": None},
        }}).json()[0]["point"]
        assert cleared["passing"] is None and cleared["constraints"]["altitude"] is None
        assert cleared["constraints"]["max_ias_kt"] == 205
        assert client.get("/api/project").json()["tables"] == before["tables"]
        assert client.get("/api/project").json()["procedures"] == before["procedures"]


def test_batch_failures_do_not_partly_change_chart(workspace):
    with TestClient(create_app(workspace.project)) as client:
        chart = client.post("/api/charts", json={"name": "图甲"}).json()
        url = f"/api/charts/{chart['id']}/points"
        original = client.get("/api/project").json()
        mixed = [{"kind": "fix", "id": "fix"}, {"kind": "navaid", "id": "missing"}]
        assert client.post(url + "/adopt", json={"position_refs": mixed}).status_code == 404
        for ref in ({"kind": "obstacle", "id": "fix"}, {"kind": "departure_tp", "object_id": "x"}):
            assert client.post(url + "/adopt", json={"position_refs": [ref]}).status_code == 422
        assert client.get("/api/project").json() == original
        point = client.post(url + "/adopt", json={"position_refs": mixed[:1]}).json()[0]["point"]
        original = client.get("/api/project").json()
        assert client.patch(url, json={"point_ids": [point["id"], "missing"],
                                       "changes": {"annotation": "不应提交"}}).status_code == 404
        assert client.patch(url, json={"point_ids": [point["id"]],
                                       "changes": {"position_ref": mixed[0]}}).status_code == 422
        assert client.get("/api/project").json() == original
        duplicate = client.get("/api/project").json()
        duplicate["charts"][0]["points"].append(point | {"id": "duplicate"})
        assert client.post("/api/project/load", json=duplicate).status_code == 422
        assert client.get("/api/project").json() == original


def test_chart_points_save_and_delete_without_changing_project_sources(workspace):
    with TestClient(create_app(workspace.project, workspace.file_path)) as client:
        before = client.get("/api/project").json()
        chart = client.post("/api/charts", json={"name": "本图"}).json()
        url = f"/api/charts/{chart['id']}"
        point = client.post(url + "/points/adopt", json={
            "position_refs": [{"kind": "fix", "id": "fix"}],
        }).json()[0]
        client.put("/api/procedures/procedure/chart", json={"chart_id": chart["id"]})
        assert client.delete("/api/procedures/procedure").status_code == 204
        assert client.get(url + "/points").json() == [point]
        assert client.post("/api/project/save", json={}).status_code == 200
        restored = client.post("/api/project/open", json={"path": str(workspace.file_path)}).json()
        assert restored["charts"][0]["points"] == [point["point"]]
        assert client.get(url + "/points").json() == [point]
        assert client.delete(url + "/points/" + point["point"]["id"]).status_code == 204
        assert client.get(url + "/points").json() == []
        assert client.delete(url).status_code == 204
        assert client.get("/api/project").json()["tables"] == before["tables"]
