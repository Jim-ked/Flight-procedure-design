from math import dist, pi, sqrt

import pytest
from fastapi.testclient import TestClient

from fpd.app import create_app
from fpd.methods.performance import calculate_turn
from fpd.methods.wind_spiral import SpiralInputError, construct_spiral
from fpd.model.data import Fix, Position
from fpd.model.map import DisplayFrame
from fpd.model.performance import TurnInput
from fpd.model.wind_spiral import SingleSpiralInput, SpiralCurve
from fpd.spatial.wind_spiral import sample_spiral, spiral_point


def curve(**changes):
    values = dict(
        center=(0, 0),
        heading_deg=0,
        turn_direction="left",
        radius_m=1000,
        wind_radius_m=500,
        drift_deg=30,
        offset_m=0,
        start_angle_deg=0,
        end_angle_deg=180,
    )
    return SpiralCurve(**(values | changes))


def inputs(**changes):
    values = dict(
        name="单螺旋",
        start={"kind": "fix", "id": "fix"},
        direction_point={"kind": "fix", "id": "direction"},
        ias_kt=205,
        altitude_m=2700,
        isa_deviation_c=15,
        bank_deg=25,
        wind_kt=60,
        turn_direction="left",
        offset_m=0,
        start_angle_deg=0,
        end_angle_deg=180,
    )
    return SingleSpiralInput(**(values | changes))


def test_p7a5_quarter_turn_and_zero_wind_offset_circle():
    # At theta=pi/2, q=250*pi; the two vectors are (0,R) and q*(sin30,cos30).
    expected = (125 * pi, 1000 + 125 * pi * sqrt(3))
    assert spiral_point(curve(), 90) == pytest.approx(expected)
    assert spiral_point(curve(turn_direction="right"), 90) == pytest.approx(
        (expected[0], -expected[1])
    )
    no_wind = curve(wind_radius_m=0, drift_deg=0, offset_m=100)
    for angle in [0, 90, 180, 270, 360]:
        assert dist(spiral_point(no_wind, angle), (0, 0)) == pytest.approx(1100)


def test_sampling_keeps_both_endpoints_in_short_and_reverse_ranges():
    for start, end in [(10, 10.0001), (270, 15), (270, 1e-7), (0, 360)]:
        geometry = curve(start_angle_deg=start, end_angle_deg=end)
        points = sample_spiral(geometry)
        assert len(points) >= 2
        assert points[0] == spiral_point(geometry, start)
        assert points[-1] == spiral_point(geometry, end)
        for index, (first, second) in enumerate(zip(points, points[1:])):
            angle = start + (end - start) * (index + 0.5) / (len(points) - 1)
            middle = tuple((a + b) / 2 for a, b in zip(first, second))
            assert dist(spiral_point(geometry, angle), middle) <= 0.25


def test_anchor_placement_drift_and_only_requested_auxiliary_parts():
    parameters = inputs(start_add_drift=True, output_options={"end_edge": True})
    performance = calculate_turn(
        TurnInput(ias_kt=205, altitude_m=2700, isa_deviation_c=15, bank_deg=25, wind_kt=60)
    )
    frame = DisplayFrame(proj_definition="local test plane")
    result = construct_spiral((0, 0), (1000, 0), parameters, performance, frame)
    assert result.curve.center == pytest.approx((performance.radius_m, 0), abs=1e-8)
    assert result.curve.start_angle_deg == performance.wind.drift_deg
    assert result.curve.end_angle_deg == 180
    assert result.base_circle is None
    assert result.start_edge is None
    assert result.end_edge[0] == result.curve.center
    assert result.end_edge[-1] == spiral_point(result.curve, 180)
    with pytest.raises(SpiralInputError, match="重合"):
        construct_spiral((0, 0), (0, 0), parameters, performance, frame)
    with pytest.raises(SpiralInputError, match="起止参数角相同"):
        construct_spiral((0, 0), (1000, 0), inputs(end_angle_deg=0), performance, frame)


def test_spiral_update_replaces_auxiliaries_and_save_reopens_parametric_result(workspace):
    workspace.project.datasets.fixes.append(
        Fix(
            id="direction",
            label="方向点",
            position=Position(
                latitude_deg=0, longitude_deg=12.4, definition={"kind": "coordinate"}
            ),
        )
    )
    before_data = workspace.project.datasets.model_dump()
    with TestClient(create_app(workspace.project, workspace.file_path)) as client:
        url = "/api/wind-spirals"
        parameters = inputs(
            output_options={"base_circle": True, "start_edge": True, "end_edge": True}
        )
        response = client.post(url, json=parameters.model_dump())
        assert response.status_code == 200
        state = response.json()
        object_id = state["object"]["id"]
        assert state["object"]["result"]["curve"]["role"] == "construction"
        assert all(
            state["map_spiral"][key] is not None
            for key in ["base_circle", "start_edge", "end_edge"]
        )
        parameters = inputs(start_angle_deg=90, end_angle_deg=0, output_options={"end_edge": True})
        updated = client.put(f"{url}/{object_id}", json=parameters.model_dump()).json()
        assert updated["object"]["id"] == object_id
        assert updated["map_spiral"]["base_circle"] is None
        assert updated["map_spiral"]["start_edge"] is None
        before = client.get("/api/project").json()
        invalid = parameters.model_dump() | {"wind_kt": 1000}
        assert client.put(f"{url}/{object_id}", json=invalid).status_code == 422
        assert client.post(url, json=invalid).status_code == 422
        assert client.get("/api/project").json() == before
        scene = client.get("/api/map").json()
        assert scene["wind_spirals"] == [updated["map_spiral"]]
        assert len(before["wind_spirals"]) == 1
        assert client.post("/api/project/save", json={}).status_code == 200
        assert client.delete(f"{url}/{object_id}").status_code == 204
        restored = client.post("/api/project/open", json={"path": str(workspace.file_path)}).json()
        assert restored == before
        assert client.get("/api/map").json() == scene
        assert restored["datasets"] == before_data
