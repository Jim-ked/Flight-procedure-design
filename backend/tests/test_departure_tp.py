from math import degrees

import pytest
from fastapi.testclient import TestClient
from tests.table_fixtures import add_record

from fpd.app import create_app
from fpd.model.data import Navaid, Runway


@pytest.fixture
def tp_workspace(workspace):
    def position(ident, longitude, elevation):
        return {"id": ident, "elevation_m": elevation, "position": {
            "latitude_deg": 0, "longitude_deg": 117 + longitude,
            "definition": {"kind": "coordinate"},
        }}

    add_record(workspace.project, Runway.model_validate({
        "id": "runway", "name": "09/27", "length_m": 2226.39, "width_m": 45,
        "positions": [position("west", 0, 900), position("east", 0.02, 950),
                      position("der-east", 0.025, 1000)],
        "directions": [
            {"id": "09", "designator": "09", "physical_end_id": "west",
             "threshold_id": "west", "departure_end_id": "der-east",
             "true_bearing_deg": 90, "magnetic_bearing_deg": 85},
            {"id": "27", "designator": "27", "physical_end_id": "east",
             "threshold_id": "east", "departure_end_id": "west",
             "true_bearing_deg": 270, "magnetic_bearing_deg": 265},
        ],
    }))
    return workspace


EQUATOR_TP_LONGITUDE = degrees(3484.848484848485 / 6378137.0)
URL = "/api/key-positions/departure-tp/preview"
INPUT = {"der": {"kind": "runway", "id": "test-runways-runway/runway", "direction_id": "09"},
         "turn_altitude_m": 1120}


def test_chart_point_tool_inputs_recompute_together_and_reject_failed_update(tp_workspace):
    add_record(tp_workspace.project, Navaid(
        id='vor', ident='VOR', name='参考台', facility_type='VOR', facility_group='VOR',
        position=tp_workspace.project.airport.arp,
    ))
    with TestClient(create_app(tp_workspace.project, tp_workspace.file_path)) as client:
        chart = client.post('/api/charts', json={'name': '离场图'}).json()
        chart_url = f"/api/charts/{chart['id']}"
        client.put('/api/procedures/procedure/chart', json={'chart_id': chart['id']})
        point = client.post(chart_url + '/departure-tps', json=INPUT).json()['point']
        ref = {'kind': 'chart_point', 'chart_id': chart['id'], 'point_id': point['id']}
        der = INPUT['der'] | {'role': 'der'}
        turn = {'name': 'TP 标称', 'start': der, 'turn_point': ref, 'ias_kt': 100, 'altitude_m': 1120,
                'isa_deviation_c': 0, 'bank_deg': 25, 'turn_direction': 'left',
                'end': {'kind': 'turn_angle', 'angle_deg': 90}}
        spiral = {'name': 'TP 风螺旋', 'start': ref, 'direction_point': der, 'direction_mode': 'inbound',
                  'ias_kt': 100, 'altitude_m': 1120, 'isa_deviation_c': 0, 'bank_deg': 25,
                  'turn_direction': 'left', 'wind_kt': 20, 'offset_m': 0, 'start_angle_deg': 0,
                  'end_angle_deg': 90}
        assert client.post('/api/nominal-turns', json=turn).status_code == 409
        first = client.post('/api/nominal-turns?procedure_id=procedure', json=turn)
        assert first.status_code == 200
        first_spiral = client.post('/api/wind-spirals?procedure_id=procedure', json=spiral)
        assert first_spiral.status_code == 200
        tolerance = client.post('/api/navaid-tolerances/vor-angular?chart_id=' + chart['id'], json={
            'station': {'kind': 'navaid', 'id': 'vor'}, 'target': ref, 'provides_track_guidance': True,
        })
        assert tolerance.status_code == 200
        before = client.get('/api/project').json()
        endpoint = chart_url + '/departure-tps/' + point['id']
        assert client.put(endpoint, json=INPUT | {'pdg_percent': 5}).status_code == 200
        after = client.get('/api/project').json()
        for collection in ['nominal_turns', 'wind_spirals', 'vor_tolerances']:
            old, updated = before[collection][0], after[collection][0]
            assert updated['id'] == old['id'] and updated['inputs'] == old['inputs']
            if collection == 'vor_tolerances':
                assert updated['chart_id'] == chart['id']
            else:
                assert updated['procedure_id'] == 'procedure'
            assert updated['result'] != old['result']
        assert after['tables'] == before['tables']
        assert client.delete(chart_url + '/points/' + point['id']).status_code == 409
        other = client.post('/api/charts', json={'name': '另图'}).json()
        assert client.put('/api/procedures/procedure/chart', json={'chart_id': other['id']}).status_code == 409
        next_xy = client.post(URL, json=INPUT | {'pdg_percent': 6}).json()['xy']
        assert client.post('/api/nominal-turns?procedure_id=procedure', json=turn | {
            'name': '重合检查构造', 'start': {'kind': 'grid_point', 'xy': next_xy},
        }).status_code == 200
        baseline = client.get('/api/project').json()
        assert client.put(endpoint, json=INPUT | {'pdg_percent': 6}).status_code == 422
        assert client.get('/api/project').json() == baseline
        client.post('/api/project/save', json={})
        reopened = client.post('/api/project/open', json={'path': str(tp_workspace.file_path)}).json()
        assert reopened == baseline


def test_default_and_changed_gradient_use_der_height_without_writing(tp_workspace):
    # 按条款构造的算例：120 m 相对高减去 5 m 起算高，默认 3.3% 得到 3484.84848… m。
    tp_workspace.save()
    disk = tp_workspace.file_path.read_bytes()
    before = tp_workspace.project.model_dump()
    with TestClient(create_app(tp_workspace.project, tp_workspace.file_path)) as client:
        defaults = client.get("/api/key-positions/departure-tp/defaults").json()
        response = client.post(URL, json=INPUT)
        assert response.status_code == 200
        result = response.json()
        assert result["inputs"]["pdg_percent"] == defaults["pdg_percent"] == 3.3
        assert result["der_elevation_m"] == 1000
        assert result["initial_height_m"] == 5
        assert result["distance_m"] == pytest.approx(3484.848484848485, abs=1e-9)
        assert result["der_position"]["longitude_deg"] == 117.025
        assert result["true_bearing_deg"] == 90
        # 赤道上 WGS84 每经度长度独立解析预期；确认使用真方位并从明确 DER 起算。
        assert result["position"]["longitude_deg"] == pytest.approx(
            117.025 + EQUATOR_TP_LONGITUDE, abs=1e-11
        )
        assert result["position"]["latitude_deg"] == pytest.approx(0, abs=1e-12)
        changed = client.post(URL, json=INPUT | {"pdg_percent": 5}).json()
        assert changed["distance_m"] == pytest.approx(2300, abs=1e-9)
        assert changed["position"]["longitude_deg"] < result["position"]["longitude_deg"]
        assert changed["xy"] != result["xy"]
        assert client.get("/api/project").json() == before
    assert tp_workspace.file_path.read_bytes() == disk


def test_opposite_direction_uses_its_own_der(tp_workspace):
    with TestClient(create_app(tp_workspace.project)) as client:
        response = client.post(URL, json={
            "der": INPUT["der"] | {"direction_id": "27"}, "turn_altitude_m": 1020,
        })
        assert response.status_code == 200
        result = response.json()
        assert result["der_elevation_m"] == 900
        assert result["true_bearing_deg"] == 270
        assert result["position"]["longitude_deg"] == pytest.approx(
            117 - EQUATOR_TP_LONGITUDE, abs=1e-11
        )
        assert result["distance_m"] == pytest.approx(3484.848484848485, abs=1e-9)


def test_invalid_conditions_do_not_substitute_or_mutate_data(tp_workspace):
    with TestClient(create_app(tp_workspace.project)) as client:
        before = client.get("/api/project").json()
        for invalid in [INPUT | {"turn_altitude_m": 1119}, INPUT | {"pdg_percent": 0},
                        INPUT | {"pdg_percent": 3.2},
                        INPUT | {"der": INPUT["der"] | {"role": "threshold"}}]:
            assert client.post(URL, json=invalid).status_code == 422
        missing = INPUT | {"der": INPUT["der"] | {"direction_id": "missing"}}
        assert client.post(URL, json=missing).status_code == 404
        assert client.get("/api/project").json() == before
        rows = next(t for t in tp_workspace.project.tables if t.category == "runways").records
        for row in rows:
            if row.values["direction"] == "09":
                row.values["true_bearing_deg"] = 360
        assert client.post(URL, json=INPUT).status_code == 422
        for row in rows:
            if row.values["direction"] == "09":
                row.values["true_bearing_deg"] = 90
            if row.values["position_id"] == "der-east":
                row.values["elevation_m"] = None
        before = client.get("/api/project").json()
        response = client.post(URL, json=INPUT)
        assert response.status_code == 422
        assert "DER 缺少标高" in response.json()["detail"]
        assert client.get("/api/project").json() == before


def test_chart_adopts_and_updates_tp_without_copying_to_base_points(tp_workspace):
    with TestClient(create_app(tp_workspace.project, tp_workspace.file_path)) as client:
        before = client.get("/api/project").json()
        chart = client.post("/api/charts", json={"name": "试验离场图"}).json()
        url = f"/api/charts/{chart['id']}"
        preview = client.post(URL, json=INPUT).json()
        response = client.post(url + "/departure-tps", json=INPUT)
        assert response.status_code == 201
        adopted = response.json()
        point = adopted["point"]
        assert point["role"] == "TP" and point["position_ref"]["kind"] == "departure_tp"
        assert adopted["position"] == preview["position"] and adopted["xy"] is None
        assert client.put(url + '/coordinates', json={'epsg': 4548}).status_code == 422
        assert client.get('/api/project').json()['charts'][0]['coordinates'] is None
        reference = {"kind": "chart_point", "chart_id": chart["id"], "point_id": point["id"]}
        local = client.post("/api/coordinates/projection-forward", json={"position": reference}).json()
        assert local["position"] == adopted["position"] and local["xy"] == preview["xy"]
        inverse = client.post("/api/coordinates/geodesic-inverse", json={
            "start": INPUT["der"] | {"role": "der"}, "end": reference,
        }).json()
        assert inverse["distance_m"] == pytest.approx(preview["distance_m"], abs=1e-7)
        client.patch(url + "/points", json={"point_ids": [point["id"]],
                                            "changes": {"annotation": "本图共用", "passing": "fly_over"}})
        endpoint = url + "/departure-tps/" + point["id"]
        changed = client.put(endpoint, json=INPUT | {"pdg_percent": 5}).json()
        assert changed["point"]["id"] == point["id"]
        assert changed["point"]["position_ref"] == point["position_ref"]
        assert changed["point"]["annotation"] == "本图共用"
        assert changed["point"]["passing"] == "fly_over"
        assert changed["position"]["longitude_deg"] < adopted["position"]["longitude_deg"]
        state = client.get("/api/project").json()
        assert state["tables"] == before["tables"]
        assert state["procedures"] == before["procedures"]
        saved = state["charts"][0]["departure_tps"]
        assert len(saved) == 1 and saved[0]["distance_m"] == pytest.approx(2300)
        assert not tp_workspace.file_path.exists()
        assert client.put(endpoint, json=INPUT | {"turn_altitude_m": 1000}).status_code == 422
        assert client.post(url + "/departure-tps", json=INPUT | {"position": preview["position"]}).status_code == 422
        other = client.post("/api/charts", json={"name": "另一张图"}).json()
        other_url = f"/api/charts/{other['id']}"
        assert client.put(other_url + "/departure-tps/" + point["id"], json=INPUT).status_code == 404
        assert client.get(url + "/points").json() == [changed]
        assert client.get("/api/project").json()["charts"][0] == state["charts"][0]
        base = client.post(other_url + "/points/adopt", json={
            "position_refs": [{"kind": "fix", "id": "fix"}],
        }).json()[0]["point"]
        assert client.put(other_url + "/departure-tps/" + base["id"], json=INPUT).status_code == 422
        assert client.post("/api/project/save", json={}).status_code == 200
        restored = client.post("/api/project/open", json={"path": str(tp_workspace.file_path)}).json()
        assert restored["charts"][0]["departure_tps"] == saved
        assert client.get(url + "/points").json() == [changed]
        broken = client.get("/api/project").json()
        broken["charts"][0]["departure_tps"] = []
        assert client.post("/api/project/load", json=broken).status_code == 422
        assert client.delete(url + "/points/" + point["id"]).status_code == 204
        assert client.get("/api/project").json()["charts"][0]["departure_tps"] == []
        assert client.get(other_url + "/points").json()[0]["point"] == base
