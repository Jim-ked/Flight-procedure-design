import csv
import io

from fastapi.testclient import TestClient

from fpd.app import create_app
from fpd.projects.storage import load_project


def client():
    api = TestClient(create_app())
    response = api.post('/api/project/new', json={"name": "数据算例", "airport_name": "示例", "icao": "TEST",
        "latitude_deg": 37, "longitude_deg": 80, "geographic_datum": "WGS84"})
    assert response.status_code == 201, response.text
    assert response.json()["project"]["tables"] == []
    return api


def payload(api, category='fixes', name='用点', rows=None, custom=None):
    fields = api.get(f'/api/project/tables/schema/{category}').json() + (custom or [])
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=[f['name'] for f in fields])
    writer.writeheader()
    writer.writerows(rows or [{"external_id": "001", "name": "同址点", "longitude_deg": "79.1234567890123", "latitude_deg": "37.1234567890123"}])
    return {"category": category, "name": name, "datum": "WGS84", "content": output.getvalue(), "fields": fields}


def commit(api, data):
    response = api.post('/api/project/tables/import', json=data)
    assert response.status_code == 201, response.text
    return response.json()


def test_multiple_tables_atomic_append_and_file_round_trip(tmp_path):
    api = client()
    rows = [{"external_id": "001", "name": "杆塔", "longitude_deg": 80, "latitude_deg": 37, "top_elevation_m": 1500}]
    inside = payload(api, 'obstacles', '50 km 内障碍物', rows)
    assert api.post('/api/project/tables/preview', json=inside).status_code == 200
    assert api.get('/api/project').json()['tables'] == []
    a = commit(api, inside)
    b = commit(api, {**inside, 'name': '50 km 外障碍物'})
    assert a['id'] != b['id'] and a['records'][0]['id'] != b['records'][0]['id']
    duplicate = api.post('/api/project/tables/import', json={**inside, 'target_id': a['id']})
    assert duplicate.status_code == 422 and '001' in duplicate.text
    wrong_datum = api.post('/api/project/tables/import', json={**inside, 'datum': 'CGCS2000'})
    assert wrong_datum.status_code == 422
    assert api.get('/api/project').json()['charts'] == []
    path = tmp_path / 'project.fpd.json'
    path.write_text(api.get('/api/project/file').text, encoding='utf-8')
    project = load_project(path)
    assert len(project.tables) == 2
    assert project.tables[0].records[0].values['external_id'] == '001'
    assert project.tables[0].records[0].values['ground_elevation_m'] is None
    assert 'datasets' not in project.model_dump()
    assert api.post('/api/project/load', json=project.model_dump()).status_code == 200


def test_fields_typed_cells_batch_atomicity_and_identity():
    api = client()
    custom = [{"name": "sequence", "alias": "序号", "type": "int32"},
              {"name": "single", "alias": "单精度", "type": "float32"},
              {"name": "double", "alias": "双精度", "type": "float64"},
              {"name": "备注", "alias": "备注", "type": "text", "max_length": 8}]
    rows = [{"external_id": f'00{i}', "name": "点", "longitude_deg": 79.1234567890123, "latitude_deg": 37,
             "sequence": i, "single": '0.1', "double": '0.1'} for i in [1, 2]]
    table = commit(api, payload(api, rows=rows, custom=custom))
    first, second = table['records']
    assert first['values']['single'] != first['values']['double']
    assert first['values']['longitude_deg'] == 79.1234567890123
    url = f"/api/project/tables/{table['id']}"
    response = api.patch(url + '/records', json=[
        {"record_id": first['id'], "field": "name", "value": "不应写入"},
        {"record_id": second['id'], "field": "sequence", "value": "2.5"}])
    assert response.status_code == 422 and '第 2 行' in response.text
    saved = api.get('/api/project').json()['tables'][0]
    assert saved['records'][0]['values']['name'] == '点'
    fields = [{**f, 'name': 'order_no', 'alias': '顺序'} if f['name'] == 'sequence' else f for f in table['fields']]
    response = api.put(url + '/fields', json={'fields': fields, 'renames': {'sequence': 'order_no'}})
    assert response.status_code == 200, response.text
    changed = response.json()
    assert changed['records'][0]['id'] == first['id']
    assert changed['records'][0]['values']['order_no'] == 1
    fields = [f for f in changed['fields'] if f['name'] != 'order_no']
    assert api.put(url + '/fields', json={'fields': fields}).status_code == 422
    assert api.put(url + '/fields', json={'fields': fields, 'confirm_delete': True}).status_code == 200
    protected = [f for f in fields if f['name'] != 'longitude_deg']
    assert api.put(url + '/fields', json={'fields': protected, 'confirm_delete': True}).status_code == 422


def test_runway_roles_share_positions_without_guessing_and_navaids_remain_distinct():
    api = client()
    rows = [dict(external_id=f'00{i}', runway='11/29', direction='11', position_id='A', role=role,
                 longitude_deg=80, latitude_deg=37, elevation_m=1400, length_m=3200, width_m=50)
            for i, role in enumerate(['threshold', 'physical_end'])]
    data = payload(api, 'runways', '跑道位置', rows)
    table = commit(api, data)
    view = api.get('/api/project/business-data').json()
    runway = view['runways'][0]
    assert len(runway['positions']) == 1
    assert runway['directions'][0]['departure_end_id'] is None
    assert api.get('/api/map').status_code == 200
    response = api.patch(f"/api/project/tables/{table['id']}/records", json=[
        {'record_id': table['records'][1]['id'], 'field': 'longitude_deg', 'value': 80.001}])
    assert response.status_code == 200
    assert all(r['values']['longitude_deg'] == 80.001 for r in response.json()['records'])
    fix = commit(api, payload(api))
    row = {**fix['records'][0]['values'], 'ident': 'AB', 'facility_type': 'VOR/DME',
           'frequency': 113.1, 'frequency_unit': 'MHz', 'channel': '78X', 'antenna_elevation_m': 1431}
    navaid = commit(api, payload(api, 'navaids', '导航台', [row]))
    assert navaid['records'][0]['id'] != fix['records'][0]['id']
    assert api.delete(f"/api/project/tables/{fix['id']}").status_code == 204
    assert len(api.get('/api/project').json()['tables']) == 2


def test_referenced_table_cannot_be_deleted_but_public_text_remains_editable():
    api = client()
    table = commit(api, payload(api))
    row_id = table['records'][0]['id']
    chart = api.post('/api/charts', json={'name': '采用数据的航图'}).json()
    adopted = api.post(f"/api/charts/{chart['id']}/points/adopt", json={
        'position_refs': [{'kind': 'fix', 'id': row_id}]})
    assert adopted.status_code == 200
    url = f"/api/project/tables/{table['id']}"
    response = api.delete(url)
    assert response.status_code == 422 and '采用数据的航图' in response.text
    assert api.patch(url + '/records', json=[{'record_id': row_id, 'field': 'name', 'value': '新名称'}]).status_code == 200
    assert api.patch(url + '/records', json=[{'record_id': row_id, 'field': 'longitude_deg', 'value': 80}]).status_code == 200
