import pytest
from fastapi.testclient import TestClient

from fpd.app import create_app
from fpd.methods.performance import TasInput, TurnInput, calculate_tas, calculate_turn


def test_recovered_round2_fixture_converted_from_kmh():
    # Published recovery log: km/h inputs; tolerances follow its displayed precision.
    result = calculate_turn(
        TurnInput(
            ias_kt=300 / 1.852,
            altitude_m=305,
            isa_deviation_c=15,
            bank_deg=15,
            wind_kt=60 / 1.852,
        )
    )
    assert result.tas_kt * 1.852 == pytest.approx(312.32, abs=0.005)
    assert result.k == pytest.approx(1.0411, abs=0.00005)
    assert result.rate_deg_s == pytest.approx(1.74, abs=0.005)
    assert result.radius_m == pytest.approx(2864, abs=0.5)
    assert result.wind.drift_deg == pytest.approx(11.08, abs=0.005)
    assert result.wind.displacement_per_deg_m == pytest.approx(9.6, abs=0.05)
    assert result.wind.displacement_90_deg_m == pytest.approx(864, abs=0.5)
    assert result.wind.c6_distance_m == pytest.approx(621, abs=0.5)
    assert not result.rate_limited


def test_rate_cap_and_optional_wind_do_not_change_tas_or_radius():
    parameters = dict(ias_kt=100, altitude_m=0, isa_deviation_c=0, bank_deg=25)
    dry = calculate_turn(TurnInput(**parameters))
    calm = calculate_turn(TurnInput(**parameters, wind_kt=0))
    assert dry.rate_limited
    assert dry.rate_deg_s == 3
    # At 3 deg/s a full circle takes 120 s: circumference = TAS * 120.
    assert dry.radius_m * 6.283185307179586 == pytest.approx(dry.tas_kt * 1852 / 3600 * 120)
    assert dry.wind is None
    assert calm.radius_m == dry.radius_m
    assert calm.wind.drift_deg == 0
    assert calm.wind.wind_radius_m == 0
    assert calculate_tas(TasInput(ias_kt=100, altitude_m=0, isa_deviation_c=0)).tas_kt == dry.tas_kt


def test_performance_api_reports_invalid_inputs_without_modifying_project(workspace):
    before = workspace.project.model_dump()
    parameters = dict(ias_kt=205, altitude_m=2700, isa_deviation_c=15, bank_deg=25)
    with TestClient(create_app(workspace.project, workspace.file_path)) as client:
        assert client.post("/api/performance/turn", json=parameters).status_code == 200
        cases = [
            ({"ias_kt": 0}, "ias_kt"),
            ({"bank_deg": 0}, "bank_deg"),
            ({"bank_deg": 90}, "bank_deg"),
            ({"altitude_m": 45000}, "altitude_m"),
            ({"isa_deviation_c": -300}, "isa_deviation_c"),
            ({"wind_kt": -1}, "wind_kt"),
            ({"wind_kt": 1000}, "wind_kt"),
        ]
        for change, field in cases:
            response = client.post("/api/performance/turn", json={**parameters, **change})
            assert response.status_code == 422
            assert response.json()["detail"][0]["loc"][-1] == field
        response = client.post(
            "/api/performance/tas",
            json={
                "ias_kt": 205,
                "altitude_m": 2700,
                "isa_deviation_c": 15,
            },
        )
        assert response.status_code == 200
        assert set(response.json()) == {"model_id", "k", "tas_kt"}
    assert workspace.project.model_dump() == before
