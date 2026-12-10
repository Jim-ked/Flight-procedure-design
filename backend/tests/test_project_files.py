from copy import deepcopy

from fastapi.testclient import TestClient

from fpd.app import create_app

NEW_PROJECT = {
    'name': '用户项目名称', 'airport_name': '用户机场名称', 'icao': 'TEST',
    'geographic_datum': 'CGCS2000', 'latitude_deg': 37.123456789, 'longitude_deg': 79.987654321,
}


def test_empty_start_and_new_project_use_only_supplied_airport_values(monkeypatch):
    def no_implicit_projection(*args):
        raise AssertionError('项目数据操作不得生成绘图坐标')

    monkeypatch.setattr('fpd.spatial.project_grid.ProjectGrid.__init__', no_implicit_projection)
    with TestClient(create_app()) as client:
        assert client.get('/api/project').json() is None
        assert client.get('/api/map').status_code == 409
        assert client.get('/api/project/file').status_code == 409
        assert client.post('/api/project/new', json=NEW_PROJECT | {'latitude_deg': 91}).status_code == 422
        assert client.get('/api/project').json() is None
        response = client.post('/api/project/new', json=NEW_PROJECT)
        assert response.status_code == 201
        state = response.json()
        project = state['project']
        assert project['name'] == NEW_PROJECT['name']
        assert project['airport']['name'] == NEW_PROJECT['airport_name']
        assert project['airport']['icao'] == 'TEST'
        assert project['airport']['arp']['latitude_deg'] == NEW_PROJECT['latitude_deg']
        assert project['airport']['arp']['longitude_deg'] == NEW_PROJECT['longitude_deg']
        assert project['tables'] == []
        assert project['charts'] == project['procedures'] == project['nominal_turns'] == []
        assert 'scene' not in state
        assert client.post('/api/project/save', json={}).status_code == 409


def test_new_save_as_and_load_preserve_original_file_and_reject_bad_project(workspace, tmp_path):
    workspace.save()
    original_bytes = workspace.file_path.read_bytes()
    with TestClient(create_app(workspace.project, workspace.file_path)) as client:
        old = client.get('/api/project').json()
        fresh = client.post('/api/project/new', json=NEW_PROJECT).json()['project']
        assert fresh['id'] != old['id']
        assert client.get('/api/project/location').json() == {'path': None}
        assert client.post('/api/project/save', json={}).status_code == 409
        assert workspace.file_path.read_bytes() == original_bytes
        exported = client.get('/api/project/file')
        assert exported.json() == fresh
        new_file = tmp_path / '用户另存名称.fpd.json'
        assert client.post('/api/project/save', json={'path': str(new_file)}).status_code == 200
        assert workspace.file_path.read_bytes() == original_bytes
        assert client.get('/api/project/location').json()['path'] == str(new_file)
        assert client.post('/api/project/browser-file').status_code == 204
        assert client.get('/api/project/location').json()['path'] is None
        assert client.post('/api/project/load', json={'name': '损坏文件'}).status_code == 422
        invalid = deepcopy(old)
        invalid['procedures'][0]['point_sequence'] = [{'id': 'bad', 'chart_point_id': 'missing'}]
        assert client.post('/api/project/load', json=invalid).status_code == 422
        assert client.get('/api/project').json() == fresh
        loaded = client.post('/api/project/load', json=old).json()
        assert loaded['project'] == old
        assert client.get('/api/project/location').json()['path'] is None
        assert client.get('/api/project/file').json() == old
        assert workspace.file_path.read_bytes() == original_bytes
