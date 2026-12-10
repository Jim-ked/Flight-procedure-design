import pytest
from pyproj import Transformer
from tests.test_project_tables import client, commit, payload


def test_chart_projection_is_explicit_shared_and_scoped():
    api = client()
    a = api.post('/api/charts', json={'name': '甲'}).json()['id']
    b = api.post('/api/charts', json={'name': '乙'}).json()['id']
    common = {'external_id': '1', 'longitude_deg': 80, 'latitude_deg': 37}
    sources = [
        commit(api, payload(api, 'fixes', '定位点', [common | {'name': 'A'}])),
        commit(api, payload(api, 'navaids', '导航台', [common | {'name': 'V', 'facility_type': 'VOR'}])),
        commit(api, payload(api, 'obstacles', '内圈', [common | {'name': '塔', 'top_elevation_m': 1500}])),
        commit(api, payload(api, 'obstacles', '外圈', [common | {'name': '山', 'top_elevation_m': 1600}])),
        commit(api, payload(api, 'runways', '跑道', [common | {'runway': '11/29', 'direction': '11',
            'position_id': 'A', 'role': 'threshold', 'length_m': 3000, 'width_m': 45}])),
    ]
    for table in sources:
        assert api.post(f'/api/charts/{a}/data', json={'table_id': table['id']}).status_code == 200
    api.post(f'/api/charts/{b}/data', json={'table_id': sources[0]['id']})
    original = api.get('/api/project').json()['tables']
    unset = api.get(f'/api/charts/{a}/scene').json()
    assert unset['frame'] is None
    assert len(unset['reference_layers']) == 5
    assert all(row['xy'] is None for layer in unset['reference_layers'] for row in layer['items'])
    first = api.put(f'/api/charts/{a}/coordinates', json={'epsg': 32644}).json()
    expected = Transformer.from_crs(4326, 32644, always_xy=True).transform(80, 37)
    for layer in first['reference_layers']:
        assert layer['items'][0]['xy'] == pytest.approx(expected)
    assert first['arp']['xy'] == pytest.approx(expected)
    assert first['tables'][0]['records'][0]['xy'] == pytest.approx(expected)
    assert api.get(f'/api/charts/{a}/points').json()[0]['xy'] == pytest.approx(expected)
    assert api.get(f'/api/charts/{b}/scene').json()['frame'] is None
    other = api.put(f'/api/charts/{b}/coordinates', json={'epsg': 32643}).json()
    assert other['tables'][0]['records'][0]['xy'] != list(expected)
    assert api.get('/api/project').json()['tables'] == original
    assert api.put(f'/api/charts/{a}/coordinates', json={'epsg': 4536}).status_code == 422
    assert api.get(f'/api/charts/{a}/scene').json()['frame']['epsg'] == 32644
    table = sources[0]
    assert api.patch(f"/api/project/tables/{table['id']}/records", json=[
        {'record_id': table['records'][0]['id'], 'field': 'longitude_deg', 'value': 80.01}]).status_code == 200
    assert api.get(f'/api/charts/{a}/scene').json()['tables'][0]['records'][0]['xy'] != list(expected)
    saved = api.get('/api/project/file').json()
    assert api.post('/api/project/load', json=saved).status_code == 200
    assert api.get(f'/api/charts/{a}/scene').json()['frame']['epsg'] == 32644
    assert api.get(f'/api/charts/{b}/scene').json()['frame']['epsg'] == 32643
    api.delete(f"/api/charts/{a}/data/{sources[3]['id']}")
    assert len(api.get(f'/api/charts/{a}/scene').json()['reference_layers']) == 4
    assert len(api.get('/api/project').json()['tables']) == 5


def test_north_east_epsg_axes_are_returned_as_drawing_east_north():
    from fpd.spatial.chart_projection import ChartProjection
    point = ChartProjection('CGCS2000', 4536).project(81, 37)
    assert point[0] == pytest.approx(500000, abs=1e-6)
    assert 4000000 < point[1] < 4200000
