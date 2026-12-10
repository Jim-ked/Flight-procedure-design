from math import atan2, degrees, dist

import pytest
from fastapi.testclient import TestClient
from tests.table_fixtures import add_record, first_row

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
    add_record(workspace.project, Navaid(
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
            first_row(workspace.project, "navaids")["facility_type"] = facility_type
            response = client.post(URL, json=inputs)
            assert response.status_code == 422
            assert "只接受 VOR" in response.json()["detail"]
        first_row(workspace.project, "navaids")["facility_type"] = "VOR"
        assert client.post(URL, json=inputs).json()["result"]["system_accuracy_deg"] == 4.5
        assert client.post(URL, json={**inputs, "target": inputs["station"]}).status_code == 422
        assert client.post(URL, json={**inputs, "station": {"kind": "fix", "id": "vor"}}).status_code == 422
        assert client.post(URL, json={**inputs, "station": {"kind": "navaid", "id": "absent"}}).status_code == 404
        del inputs["provides_track_guidance"]
        assert client.post(URL, json=inputs).status_code == 422


def test_construction_chart_ownership_update_save_reopen_and_delete(workspace):
    add_station(workspace)
    url = URL.removesuffix('/preview')
    inputs = {"station": {"kind": "navaid", "id": "vor"},
              "target": {"kind": "fix", "id": "fix"}, "provides_track_guidance": True}
    with TestClient(create_app(workspace.project, workspace.file_path)) as client:
        project_object = client.post(url, json=inputs).json()['object']
        assert project_object['chart_id'] is None
        chart_id = client.post('/api/charts', json={'name': '本图'}).json()['id']
        other_id = client.post('/api/charts', json={'name': '另图'}).json()['id']
        chart_url = f'/api/charts/{chart_id}'
        point = client.post(chart_url + '/points/adopt', json={'position_refs': [inputs['target']]}).json()[0]['point']
        inputs['target'] = {'kind': 'chart_point', 'chart_id': chart_id, 'point_id': point['id']}
        assert client.post(url, json=inputs).status_code == 422
        assert client.post(url + f'?chart_id={other_id}', json=inputs).status_code == 422
        created = client.post(url + f'?chart_id={chart_id}', json=inputs).json()
        object_id = created['object']['id']
        assert created['object']['result'] == client.post(URL, json=inputs).json()['result']
        assert not workspace.file_path.exists()
        assert client.delete(chart_url + '/points/' + point['id']).status_code == 409
        baseline = client.get('/api/project').json()
        invalid = inputs | {'target': inputs['station']}
        assert client.put(url + '/' + object_id, json=invalid).status_code == 422
        assert client.get('/api/project').json() == baseline
        updated = client.put(url + '/' + object_id, json=inputs | {'provides_track_guidance': False}).json()
        assert updated['object']['id'] == object_id
        assert updated['object']['chart_id'] == chart_id
        assert updated['object']['result']['system_accuracy_deg'] == 4.5
        assert updated['map_construction']['label'] == 'VOR · VOR/DME → 示例点'
        client.put('/api/procedures/procedure/chart', json={'chart_id': chart_id})
        assert client.delete('/api/procedures/procedure').status_code == 204
        assert len(client.get('/api/project').json()['vor_tolerances']) == 2
        scene = client.get('/api/map').json()
        assert scene['vor_tolerances'][-1] == updated['map_construction']
        client.post('/api/project/save', json={})
        saved = client.get('/api/project').json()
        assert client.delete(url + '/' + object_id).status_code == 204
        assert client.post('/api/project/open', json={'path': str(workspace.file_path)}).json() == saved
        assert client.get('/api/map').json() == scene
        assert client.delete(chart_url).status_code == 204
        assert [o['id'] for o in client.get('/api/project').json()['vor_tolerances']] == [project_object['id']]
        assert client.delete(url + '/' + project_object['id']).status_code == 204
        assert client.get('/api/map').json()['vor_tolerances'] == []
