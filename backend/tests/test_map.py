from math import hypot

import pytest
from fastapi.testclient import TestClient
from pyproj import Geod

from fpd.app import create_app
from fpd.execution.map_scene import runway_outline
from fpd.model.data import Position, Runway, RunwayDirection, RunwayPosition
from fpd.spatial.local_frame import LocalFrame


def test_local_frame_preserves_origin_distance_and_axis():
    origin = Position(latitude_deg=37, longitude_deg=80, definition={"kind": "coordinate"})
    frame = LocalFrame(origin)
    assert frame.project(origin) == pytest.approx((0, 0), abs=1e-8)
    geod = Geod(ellps="WGS84")
    for bearing, expected in [
        (0, (0, 10000)),
        (90, (10000, 0)),
        (225, (-7071.067812, -7071.067812)),
    ]:
        lon, lat, _ = geod.fwd(80, 37, bearing, 10000)
        position = Position(latitude_deg=lat, longitude_deg=lon, definition={"kind": "coordinate"})
        assert frame.project(position) == pytest.approx(expected, abs=1e-5)
    assert origin.longitude_deg == 80
    assert origin.latitude_deg == 37


def test_runway_geometry_uses_endpoint_references_and_width():
    origin = Position(latitude_deg=0, longitude_deg=0, definition={"kind": "coordinate"})
    endpoint = Position(latitude_deg=0, longitude_deg=0.01, definition={"kind": "coordinate"})
    runway = Runway(
        id="09/27",
        name="09/27",
        length_m=1113.2,
        width_m=45,
        positions=[
            RunwayPosition(id="east", position=endpoint),
            RunwayPosition(id="west", position=origin),
        ],
        directions=[
            RunwayDirection(
                id="09",
                designator="09",
                physical_end_id="west",
                threshold_id="west",
                departure_end_id="east",
                true_bearing_deg=90,
                magnetic_bearing_deg=90,
            ),
            RunwayDirection(
                id="27",
                designator="27",
                physical_end_id="east",
                threshold_id="east",
                departure_end_id="west",
                true_bearing_deg=270,
                magnetic_bearing_deg=270,
            ),
        ],
    )
    ring = runway_outline(runway, LocalFrame(origin)).ring
    assert ring[0] == ring[-1]
    assert hypot(ring[0][0] - ring[1][0], ring[0][1] - ring[1][1]) == pytest.approx(45)
    assert ring[2][0] == pytest.approx(1113.1949079)
    assert sum(point[0] for point in ring[:2]) / 2 == pytest.approx(0)


def test_map_api_retains_record_identity_without_modifying_project(workspace):
    before = workspace.project.model_dump()
    with TestClient(create_app(workspace.project, workspace.file_path)) as client:
        response = client.get("/api/map")
    assert response.status_code == 200
    scene = response.json()
    assert scene["frame"]["unit"] == "m"
    assert scene["fixes"] == [{"id": "fix", "label": "示例点", "xy": [0, 0]}]
    assert scene["arp"]["xy"] == [0, 0]
    assert workspace.project.model_dump() == before
