from fastapi.testclient import TestClient
from tests.table_fixtures import add_record

from fpd.app import create_app
from fpd.model.data import Fix, Position


def test_human_names_chart_assignment_and_save_reload(workspace):
    original = workspace.project.model_dump()
    with TestClient(create_app(workspace.project, workspace.file_path)) as client:
        assert client.get('/api/project').json()['charts'] == []
        assert client.post('/api/charts', json={'name': '   '}).status_code == 422
        assert client.patch('/api/project', json={'name': '人工项目名称'}).status_code == 200
        chart = client.post('/api/charts', json={'name': '自定航图甲', 'number': '图一'}).json()
        url = f"/api/charts/{chart['id']}"
        second = client.post('/api/charts', json={'name': '自定航图乙'}).json()
        created = []
        for kind in ('departure', 'arrival', 'approach'):
            response = client.post(url + '/procedures', json={'name': kind + '自定名称', 'kind': kind})
            assert response.status_code == 201
            created.append(response.json())
        assigned = client.put('/api/procedures/procedure/chart', json={'chart_id': chart['id']})
        assert assigned.status_code == 200
        assert assigned.json()['point_sequence'] == original['procedures'][0]['point_sequence']
        assert client.put('/api/procedures/procedure/chart', json={'chart_id': 'missing'}).status_code == 404
        renamed = client.patch(url, json={'name': '修改后的航图名称'}).json()
        assert renamed['id'] == chart['id'] and renamed['number'] == '图一'
        proc_url = '/api/procedures/' + created[0]['id']
        assert client.patch(proc_url, json={'name': '手工程序代号'}).json()['id'] == created[0]['id']
        client.put(proc_url + '/chart', json={'chart_id': second['id']})
        views = {chart['id']: {'layers': {}}, created[0]['id']: {'layers': {}}}
        assert client.put('/api/project/map-views', json=views).status_code == 200
        client.post('/api/project/save', json={})
        restored = client.post('/api/project/open', json={'path': str(workspace.file_path)}).json()
        assert restored['name'] == '人工项目名称'
        assert restored['charts'][0] == renamed
        assert restored['procedures'][1]['name'] == '手工程序代号'
        assert restored['procedures'][1]['chart_id'] == second['id']
        assert restored['tables'] == original['tables']
        assert restored['airport'] == original['airport']


def test_delete_chart_removes_only_owned_programs_and_results(workspace):
    add_record(workspace.project, Fix(
        id='second', label='第二点',
        position=Position(latitude_deg=0, longitude_deg=117.4, definition={'kind': 'coordinate'}),
    ))
    original = workspace.project.model_dump()
    inputs = {
        'name': '局部构造', 'start': {'kind': 'fix', 'id': 'fix'},
        'turn_point': {'kind': 'fix', 'id': 'second'}, 'ias_kt': 205, 'altitude_m': 2700,
        'isa_deviation_c': 15, 'bank_deg': 25, 'turn_direction': 'left',
        'end': {'kind': 'turn_angle', 'angle_deg': 90},
    }
    with TestClient(create_app(workspace.project, workspace.file_path)) as client:
        chart = client.post('/api/charts', json={'name': '删除范围'}).json()
        url = '/api/charts/' + chart['id']
        owners = [client.post(url + '/procedures', json={'name': name, 'kind': 'departure'}).json()
                  for name in ('甲', '乙')]
        for owner in owners:
            assert client.post('/api/nominal-turns?procedure_id=' + owner['id'], json=inputs).status_code == 200
        kept = client.post('/api/nominal-turns', json=inputs).json()['object']
        client.put('/api/project/map-views', json={chart['id']: {'layers': {}}, owners[0]['id']: {'layers': {}}})
        assert client.delete('/api/procedures/' + owners[1]['id']).status_code == 204
        assert len(client.get('/api/project').json()['nominal_turns']) == 2
        assert client.delete(url).status_code == 204
        after = client.get('/api/project').json()
        assert after['charts'] == [] and after['map_views'] == {}
        assert after['procedures'] == original['procedures']
        assert after['nominal_turns'] == [kept]
        assert after['tables'] == original['tables']
