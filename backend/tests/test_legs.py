from fastapi.testclient import TestClient

from fpd.app import create_app


def test_shared_leg_edit_order_independence_and_reload(workspace):
    with TestClient(create_app(workspace.project, workspace.file_path)) as client:
        chart = client.post('/api/charts', json={'name': '人工航图名'}).json()
        base = '/api/charts/' + chart['id']
        programs = [client.post(base + '/procedures', json={'name': n, 'kind': 'departure'}).json()
                    for n in ('甲程序', '乙程序')]
        urls = ['/api/procedures/' + p['id'] for p in programs]
        leg = client.post(base + '/legs', json={'name': '共同初始段'}).json()['leg']
        unique = client.post(base + '/legs', json={'name': '甲分支'}).json()['leg']
        uses = [client.post(url + '/leg-uses', json={'leg_id': leg['id']}).json() for url in urls]
        branch = client.post(urls[0] + '/leg-uses', json={'leg_id': unique['id']}).json()
        repeated = client.post(urls[0] + '/leg-uses', json={'leg_id': leg['id']}).json()
        assert repeated['id'] != uses[0]['id']
        edited = client.patch(base + '/legs/' + leg['id'], json={'name': '共用初始段'}).json()
        assert {p['name'] for p in edited['users']} == {'甲程序', '乙程序'}
        order = [repeated['id'], branch['id'], uses[0]['id']]
        response = client.put(urls[0] + '/leg-uses/order', json={'use_ids': order})
        assert [u['id'] for u in response.json()] == order
        assert client.put(urls[0] + '/leg-uses/order', json={'use_ids': [order[0]] * 3}).status_code == 422
        independent = client.post(urls[0] + '/leg-uses/' + repeated['id'] + '/independent',
                                  json={'name': '甲独用段'}).json()['leg']
        assert independent['id'] != leg['id']
        current = client.get('/api/project').json()
        first = next(p for p in current['procedures'] if p['id'] == programs[0]['id'])
        assert [u['leg_id'] for u in first['leg_uses']] == [independent['id'], unique['id'], leg['id']]
        client.post('/api/project/save', json={})
        restored = client.post('/api/project/open', json={'path': str(workspace.file_path)}).json()
        assert restored == current
        client.delete(urls[0] + '/leg-uses/' + uses[0]['id'])
        blocked = client.delete(base + '/legs/' + leg['id'])
        assert blocked.status_code == 409 and '乙程序' in blocked.json()['detail']
        client.delete(urls[1])
        assert client.delete(base + '/legs/' + leg['id']).status_code == 204
        assert client.delete(base).status_code == 204
        remaining = client.get('/api/project').json()
        assert remaining['charts'] == []
        assert [p['id'] for p in remaining['procedures']] == ['procedure']


def test_leg_scope_invalid_load_and_point_sequences(workspace):
    original_sequence = workspace.project.procedures[0].point_sequence
    with TestClient(create_app(workspace.project)) as client:
        charts = [client.post('/api/charts', json={'name': name}).json() for name in ('甲图', '乙图')]
        bases = ['/api/charts/' + c['id'] for c in charts]
        proc = client.post(bases[0] + '/procedures', json={'name': '甲程序', 'kind': 'departure'}).json()
        url = '/api/procedures/' + proc['id']
        leg = client.post(bases[0] + '/legs', json={'name': '手工名称'}).json()['leg']
        other = client.post(bases[1] + '/legs', json={'name': '另一航图的段'}).json()['leg']
        assert client.post(bases[0] + '/legs', json={'name': '  '}).status_code == 422
        assert client.post(url + '/leg-uses', json={'leg_id': other['id']}).status_code == 404
        assert client.post('/api/procedures/procedure/leg-uses', json={'leg_id': leg['id']}).status_code == 422
        use = client.post(url + '/leg-uses', json={'leg_id': leg['id']}).json()
        assert client.put(url + '/chart', json={'chart_id': charts[1]['id']}).status_code == 409
        before = client.get('/api/project').json()
        invalid = client.get('/api/project').json()
        invalid['charts'][0]['legs'] = []
        assert client.post('/api/project/load', json=invalid).status_code == 422
        assert client.get('/api/project').json() == before
        client.delete(url + '/leg-uses/' + use['id'])
        assert client.put(url + '/chart', json={'chart_id': charts[1]['id']}).status_code == 200
        assert workspace.project.procedures[0].point_sequence == original_sequence
