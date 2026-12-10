from fastapi.testclient import TestClient
from tests.table_fixtures import add_record

from fpd.app import create_app
from fpd.execution.chart_points import adopt_positions
from fpd.execution.map_scene import map_scene
from fpd.execution.navaid_tolerance import preview_vor_angular
from fpd.execution.nominal import calculate_nominal
from fpd.execution.wind_spiral import calculate_spiral
from fpd.model.data import ChartRecordRef, Fix, Navaid, Position
from fpd.model.navaid_tolerance import VorAngularInput
from fpd.model.nominal import NominalInput
from fpd.model.procedure import Chart
from fpd.model.wind_spiral import SingleSpiralInput


def test_existing_tools_share_project_grid_and_unset_chart_has_no_xy(workspace, monkeypatch):
    project = workspace.project
    point = Position(latitude_deg=0.01, longitude_deg=117.36, definition={"kind": "coordinate"})
    add_record(project, Fix(id="b", label="B", position=point))
    add_record(project, Navaid(
        id="vor", ident="VOR", name="台站", facility_type="VOR", facility_group="VOR",
        position=project.airport.arp,
    ))
    chart = Chart(id="chart", name="测试航图")
    project.charts.append(chart)
    before = project.model_dump()
    scene = map_scene(project)

    def no_individual_projection(*args):
        raise AssertionError("Existing data must use the prepared project XY")

    monkeypatch.setattr(project.grid.projection, "project", no_individual_projection)
    row = adopt_positions(project, chart, [ChartRecordRef(kind="fix", id="b")])[0]
    assert row.xy is None
    parameters = dict(
        name="构造", ias_kt=100, altitude_m=1000, isa_deviation_c=0,
        bank_deg=25, turn_direction="left",
    )
    start = {"kind": "airport"}
    target = {"kind": "chart_point", "chart_id": chart.id, "point_id": row.point.id}
    nominal = calculate_nominal(project, "turn", NominalInput(
        **parameters, start=start, turn_point=target, end={"kind": "turn_angle", "angle_deg": 90},
    ))
    assert nominal.result.geometry.inbound.start == scene.arp.xy
    assert nominal.result.geometry.inbound.end == scene.fixes[1].xy
    spiral = calculate_spiral(project, "spiral", SingleSpiralInput(
        **parameters, start=target, direction_point=start, direction_mode="inbound",
        wind_kt=20, offset_m=0, start_angle_deg=0, end_angle_deg=180,
    ))
    assert spiral.result.frame == scene.frame
    vor = preview_vor_angular(project, VorAngularInput(
        station={"kind": "navaid", "id": "vor"}, target=target, provides_track_guidance=True,
    ))
    assert vor.result.reference_axis.start == scene.navaids[0].xy
    assert vor.result.reference_axis.end == scene.fixes[1].xy
    assert map_scene(project).fixes == scene.fixes
    assert project.model_dump()["tables"] == before["tables"]


def test_loading_changed_data_rebuilds_grid_and_preserves_source(workspace):
    with TestClient(create_app(workspace.project)) as client:
        original = client.get("/api/map").json()
        data = client.get("/api/project").json()
        source = data["tables"][0]["records"][0]["values"]
        source["longitude_deg"] += 0.01
        loaded = client.post("/api/project/load", json=data)
        assert loaded.status_code == 200
        current = client.get("/api/map").json()
        assert current["frame"] == original["frame"]
        assert current["fixes"][0]["xy"] != original["fixes"][0]["xy"]
        assert client.get("/api/project/file").json()["tables"] == data["tables"]
