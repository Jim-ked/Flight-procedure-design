from fastapi.testclient import TestClient

from fpd.app import create_app
from fpd.model.data import Fix, Position


def test_create_in_program_and_edit_are_atomic(workspace):
    workspace.project.datasets.fixes.append(Fix(id='end', label='终点', position=Position(latitude_deg=0, longitude_deg=12.4, definition={'kind': 'coordinate'})))
    with TestClient(create_app(workspace.project)) as client:
        chart = client.post('/api/charts', json={'name': '原子操作'}).json()
        procedure = client.post('/api/charts/' + chart['id'] + '/procedures', json={'name': '甲', 'kind': 'departure'}).json()
        url = '/api/procedures/' + procedure['id'] + '/legs'
        definition = {'start': {'kind': 'fix', 'id': 'fix'}, 'end': {'kind': 'fix', 'id': 'end'}}
        before = client.get('/api/project').json()
        bad = {'name': '失败的新建', 'definition': {**definition, 'end': definition['start']}}
        assert client.post(url, json=bad).status_code == 422
        assert client.get('/api/project').json() == before
        response = client.post(url, json={'name': '直接加入', 'definition': definition})
        assert response.status_code == 201
        state = response.json()
        assert state['use']['leg_id'] == state['leg']['id']
        assert state['users'][0]['procedure_id'] == procedure['id']
        current = client.get('/api/project').json()
        assert current['procedures'][-1]['leg_uses'] == [state['use']]
        leg_url = '/api/charts/' + chart['id'] + '/legs/' + state['leg']['id']
        assert client.put(leg_url, json=bad).status_code == 422
        assert client.get('/api/project').json() == current
        reverse = {'start': definition['end'], 'end': definition['start']}
        changed = client.put(leg_url, json={'name': '同次编辑', 'definition': reverse}).json()
        assert changed['leg']['name'] == changed['geometry']['label'] == '同次编辑'
        assert changed['leg']['definition']['start'] == definition['end']
        assert client.post('/api/procedures/procedure/legs', json={'name': '未归属', 'definition': definition}).status_code == 422
        assert len(client.get('/api/project').json()['charts'][0]['legs']) == 1
