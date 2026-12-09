from fastapi.testclient import TestClient

from fpd.app import create_app


def test_sequence_shares_chart_attributes_repeats_reorders_and_saves(workspace):
    with TestClient(create_app(workspace.project, workspace.file_path)) as client:
        chart = client.post('/api/charts', json={'name': '本图'}).json()
        base = f"/api/charts/{chart['id']}"
        point = client.post(base + '/points/adopt', json={'position_refs': [{'kind': 'fix', 'id': 'fix'}]}).json()[0]['point']
        client.put('/api/procedures/procedure/chart', json={'chart_id': chart['id']})
        other = client.post(base + '/procedures', json={'name': '另一个程序', 'kind': 'departure'}).json()
        url = '/api/procedures/procedure/point-sequence'
        rows = client.post(url, json={'point_ids': [point['id'], point['id']]}).json()
        ids = [row['occurrence']['id'] for row in rows]
        assert len(set(ids)) == 2
        other_url = f"/api/procedures/{other['id']}/point-sequence"
        client.post(other_url, json={'point_ids': [point['id']]})
        client.patch(base + '/points', json={'point_ids': [point['id']], 'changes': {'role': 'TP'}})
        assert all(row['location']['point']['role'] == 'TP' for row in client.get(url).json())
        assert client.get(other_url).json()[0]['location']['point']['role'] == 'TP'
        assert client.delete(base + '/points/' + point['id']).status_code == 409
        assert client.put(url, json={'occurrence_ids': ids[::-1]}).status_code == 200
        before = client.get('/api/project').json()
        assert client.put(url, json={'occurrence_ids': [ids[0], ids[0]]}).status_code == 409
        assert client.post(url, json={'point_ids': [point['id'], 'missing']}).status_code == 404
        assert client.get('/api/project').json() == before
        assert client.post('/api/project/save', json={}).status_code == 200
        restored = client.post('/api/project/open', json={'path': str(workspace.file_path)}).json()
        assert restored == before
        assert restored['charts'][0]['legs'] == []
        assert client.delete(url + '/' + ids[0]).status_code == 200
        assert len(client.get(url).json()) == 1
        assert client.delete('/api/procedures/procedure').status_code == 204
        assert len(client.get(base + '/points').json()) == 1
        assert client.delete('/api/procedures/' + other['id']).status_code == 204
        assert client.delete(base + '/points/' + point['id']).status_code == 204


def test_no_cross_chart_references_or_old_schema(workspace):
    with TestClient(create_app(workspace.project)) as client:
        chart = client.post('/api/charts', json={'name': '图甲'}).json()
        other = client.post('/api/charts', json={'name': '图乙'}).json()
        point = client.post(f"/api/charts/{chart['id']}/points/adopt", json={'position_refs': [{'kind': 'fix', 'id': 'fix'}]}).json()[0]['point']
        client.put('/api/procedures/procedure/chart', json={'chart_id': other['id']})
        assert client.post('/api/procedures/procedure/point-sequence', json={'point_ids': [point['id']]}).status_code == 404
        invalid = client.get('/api/project').json()
        invalid['procedures'][0]['point_sequence'] = [{'id': 'x', 'chart_point_id': point['id']}]
        assert client.post('/api/project/load', json=invalid).status_code == 422
        invalid['procedures'][0]['point_sequence'] = []
        invalid['procedures'][0]['point_uses'] = []
        assert client.post('/api/project/load', json=invalid).status_code == 422
        assert client.get('/api/procedures/procedure/paths/path').status_code == 404
