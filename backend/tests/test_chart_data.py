from tests.test_project_tables import client, commit, payload


def test_chart_references_follow_source_and_keep_properties_local():
    api = client()
    table = commit(api, payload(api))
    source_id = table['records'][0]['id']
    chart = api.post('/api/charts', json={'name': '航图甲'}).json()
    second = api.post('/api/charts', json={'name': '航图乙'}).json()
    url = f"/api/charts/{chart['id']}/data"
    other = f"/api/charts/{second['id']}/data"
    selected = {'table_id': table['id'], 'record_ids': [source_id]}
    first = api.post(url, json=selected).json()[0]
    point_id = first['records'][0]['point']['id']
    api.post(other, json=selected)
    assert api.post(url, json=selected).json()[0]['records'][0]['point']['id'] == point_id
    assert api.post(url, json={'table_id': table['id']}).json()[0]['mode'] == 'all'
    assert api.patch(url + '/points/' + point_id, json={'annotation': '仅本图'}).status_code == 200
    assert api.get(other).json()[0]['records'][0]['point']['annotation'] == ''
    assert 'annotation' not in api.get('/api/project').json()['tables'][0]['records'][0]['values']
    added = api.post(f"/api/project/tables/{table['id']}/records", json={'values': {
        'external_id': '002', 'name': '新增点', 'longitude_deg': 80, 'latitude_deg': 37}})
    assert added.status_code == 201
    assert len(api.get(url).json()[0]['records']) == 2
    assert len(api.get(other).json()[0]['records']) == 1
    assert api.delete(f"/api/project/tables/{table['id']}").status_code == 422
    saved = api.get('/api/project/file').json()
    assert api.post('/api/project/load', json=saved).status_code == 200
    assert api.get(url).json()[0]['records'][0]['point']['annotation'] == '仅本图'
    bound = api.get('/api/project').json()
    bound['procedures'] = [{'id': 'p', 'name': '使用中的程序', 'kind': 'departure', 'chart_id': chart['id'],
                            'point_sequence': [{'id': 'use', 'chart_point_id': point_id}]}]
    assert api.post('/api/project/load', json=bound).status_code == 200
    assert api.delete(url + '/' + table['id']).status_code == 422
    assert len(api.get(url).json()[0]['records']) == 2
    assert api.delete('/api/procedures/p').status_code == 204
    assert api.post(url + f"/{table['id']}/remove-records", json=[source_id]).json()[0]['mode'] == 'selected'
    assert api.delete(other + '/' + table['id']).status_code == 200
    assert len(api.get('/api/project').json()['tables'][0]['records']) == 2


def test_all_four_categories_can_be_referenced_without_projection(monkeypatch):
    def no_projection(*args):
        raise AssertionError('引用项目数据不应触发投影')

    monkeypatch.setattr('fpd.spatial.project_grid.ProjectGrid.__init__', no_projection)
    api = client()
    chart = api.post('/api/charts', json={'name': '数据航图'}).json()
    url = f"/api/charts/{chart['id']}/data"
    inputs = {
        'fixes': {'external_id': '1', 'name': '点', 'longitude_deg': 80, 'latitude_deg': 37},
        'obstacles': {'external_id': '1', 'name': '塔', 'longitude_deg': 80, 'latitude_deg': 37, 'top_elevation_m': 1500},
        'navaids': {'external_id': '1', 'name': '台', 'longitude_deg': 80, 'latitude_deg': 37, 'facility_type': 'VOR'},
        'runways': {'external_id': '1', 'runway': '11/29', 'direction': '11', 'position_id': 'A', 'role': 'threshold', 'longitude_deg': 80, 'latitude_deg': 37, 'length_m': 3200, 'width_m': 50},
    }
    for category, row in inputs.items():
        table = commit(api, payload(api, category, category, [row]))
        assert api.post(url, json={'table_id': table['id']}).status_code == 200
    assert len(api.get(url).json()) == 4
    assert len(api.get('/api/project').json()['charts'][0]['points']) == 2
