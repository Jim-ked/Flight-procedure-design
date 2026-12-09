from math import hypot

import pytest
from fastapi.testclient import TestClient

from fpd.app import create_app
from fpd.execution.map_scene import runway_outline
from fpd.model.data import Position, Runway, RunwayDirection, RunwayPosition
from fpd.spatial.project_projection import ProjectProjection


def test_project_projection_matches_independent_reference_and_keeps_one_zone():
    origin = Position(latitude_deg=39.124353, longitude_deg=117.346183, definition={"kind": "coordinate"})
    frame = ProjectProjection(origin)
    # Original fpd PROJ_REFERENCE.md, fixed CM117E; the second point crosses a zone boundary.
    for lat, lon, expected in [
        (39.124353, 117.346183, (529936.0628666884, 4332366.307251088)),
        (39.2, 118.6, (638214.8574548216, 4341927.356207282)),
        (39, 117, (500000, 4318503.984691529)),
    ]:
        point = Position(latitude_deg=lat, longitude_deg=lon, definition={"kind": "coordinate"})
        assert frame.project(point) == pytest.approx(expected, rel=0, abs=1e-6)
        assert frame.unproject(*expected) == pytest.approx((lon, lat), rel=0, abs=1e-10)
    assert frame.description.epsg == 4548
    assert frame.description.central_meridian_deg == 117
    assert origin.longitude_deg == 117.346183


def test_runway_geometry_uses_endpoint_references_and_width():
    origin = Position(latitude_deg=0, longitude_deg=117, definition={"kind": "coordinate"})
    endpoint = Position(latitude_deg=0, longitude_deg=117.01, definition={"kind": "coordinate"})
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
    frame = ProjectProjection(origin)
    ring = runway_outline(runway, {p.id: frame.project(p.position) for p in runway.positions}).ring
    assert ring[0] == ring[-1]
    assert hypot(ring[0][0] - ring[1][0], ring[0][1] - ring[1][1]) == pytest.approx(45)
    assert ring[2][0] == pytest.approx(501113.1949136, abs=1e-6)
    assert sum(point[0] for point in ring[:2]) / 2 == pytest.approx(500000)


def test_map_api_retains_record_identity_without_modifying_project(workspace):
    before = workspace.project.model_dump()
    with TestClient(create_app(workspace.project, workspace.file_path)) as client:
        response = client.get("/api/map")
    assert response.status_code == 200
    scene = response.json()
    assert scene["frame"]["unit"] == "m"
    assert scene["fixes"] == [{"id": "fix", "label": "示例点", "xy": scene["arp"]["xy"]}]
    assert scene["arp"]["xy"][0] > 500000
    assert scene["frame"]["epsg"] == 4548
    assert workspace.project.model_dump() == before
