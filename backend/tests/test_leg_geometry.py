import pytest
from fastapi.testclient import TestClient

from fpd.app import create_app
from fpd.model.data import Fix, Position
from fpd.spatial.project_projection import ProjectProjection


def test_geodesic_definition_precision_shared_update_and_copy(workspace):
    start = workspace.project.datasets.fixes[0]
    start.position = Position(latitude_deg=0, longitude_deg=117, definition={'kind': 'coordinate'})
    end = Fix(id='end', label='终点', position=Position(latitude_deg=0, longitude_deg=118, definition={'kind': 'coordinate'}))
    workspace.project.datasets.fixes.append(end)
    original_data = workspace.project.datasets.model_dump()
    with TestClient(create_app(workspace.project, workspace.file_path)) as client:
        chart = client.post('/api/charts', json={'name': '几何算例'}).json()
        base = '/api/charts/' + chart['id']
        leg = client.post(base + '/legs', json={'name': '直线部分'}).json()['leg']
        url = base + '/legs/' + leg['id']
        programs = [client.post(base + '/procedures', json={'name': n, 'kind': 'departure'}).json() for n in ('甲', '乙')]
        uses = [client.post('/api/procedures/' + p['id'] + '/leg-uses', json={'leg_id': leg['id']}).json() for p in programs]
        definition = {'kind': 'geodesic', 'start': {'kind': 'fix', 'id': 'fix'}, 'end': {'kind': 'fix', 'id': 'end'}}
        state = client.put(url + '/definition', json=definition).json()
        geometry = state['geometry']
        # WGS84 赤道一度：a*pi/180；独立已知数值，不调用待测算法求期望。
        assert geometry['distance_m'] == pytest.approx(111319.49079327357, abs=1e-6)
        assert geometry['initial_true_bearing_deg'] == pytest.approx(90)
        frame = ProjectProjection(workspace.project.airport.arp)
        assert geometry['coordinates'][0] == list(frame.project(start.position))
        assert geometry['coordinates'][-1] == list(frame.project(end.position))
        assert len(geometry['coordinates']) > 2
        assert len(state['users']) == 2
        assert len(client.get('/api/map').json()['leg_tracks']) == 1
        copied = client.post('/api/procedures/' + programs[0]['id'] + '/leg-uses/' + uses[0]['id'] + '/independent', json={'name': '独用反向'}).json()
        reverse = {'kind': 'geodesic', 'start': definition['end'], 'end': definition['start']}
        changed = client.put(base + '/legs/' + copied['leg']['id'] + '/definition', json=reverse).json()
        assert changed['geometry']['initial_true_bearing_deg'] == pytest.approx(270)
        tracks = client.get('/api/map').json()['leg_tracks']
        assert tracks[0]['coordinates'] == geometry['coordinates']
        client.post('/api/project/save', json={})
        client.post('/api/project/open', json={'path': str(workspace.file_path)})
        assert client.get('/api/map').json()['leg_tracks'] == tracks
        assert workspace.project.datasets.model_dump() == original_data
        assert client.delete(url + '/definition').status_code == 204
        assert len(client.get('/api/map').json()['leg_tracks']) == 1


def test_invalid_definition_preserves_previous_and_no_implicit_track(workspace):
    workspace.project.datasets.fixes.append(Fix(id='same', label='同址点', position=workspace.project.datasets.fixes[0].position.model_copy(deep=True)))
    with TestClient(create_app(workspace.project)) as client:
        chart = client.post('/api/charts', json={'name': '边界算例'}).json()
        base = '/api/charts/' + chart['id']
        leg = client.post(base + '/legs', json={'name': '未定义'}).json()['leg']
        url = base + '/legs/' + leg['id'] + '/definition'
        assert client.get('/api/map').json()['leg_tracks'] == []
        same = {'start': {'kind': 'fix', 'id': 'fix'}, 'end': {'kind': 'fix', 'id': 'same'}}
        assert client.put(url, json=same).status_code == 422
        workspace.project.datasets.fixes.append(Fix(id='short', label='近点', position=Position(latitude_deg=0, longitude_deg=117.346, definition={'kind': 'coordinate'})))
        valid = {**same, 'end': {'kind': 'fix', 'id': 'short'}}
        response = client.put(url, json=valid)
        assert response.status_code == 200
        assert len(response.json()['geometry']['coordinates']) == 2
        before = client.get('/api/project').json()
        missing = {**same, 'end': {'kind': 'fix', 'id': 'missing'}}
        assert client.put(url, json=missing).status_code == 404
        assert client.put(url, json={**same, 'end': {'kind': 'obstacle', 'id': 'same'}}).status_code == 422
        assert client.put(url, json={**same, 'kind': 'heading_to_altitude'}).status_code == 422
        invalid = client.get('/api/project').json()
        invalid['charts'][0]['legs'][0]['definition'] = missing
        assert client.post('/api/project/load', json=invalid).status_code == 404
        assert client.get('/api/project').json() == before
