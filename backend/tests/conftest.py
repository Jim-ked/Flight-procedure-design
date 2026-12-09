import pytest

from fpd.execution.workspace import Workspace
from fpd.model.data import Airport, Datasets, Fix, Position
from fpd.model.procedure import Procedure
from fpd.model.project import Project


@pytest.fixture
def workspace(tmp_path):
    position = Position(
        latitude_deg=0,
        longitude_deg=117.34567891,
        definition={"kind": "coordinate"},
        published={"latitude_raw": "N000000", "elevation_ft_published": 1234},
    )
    project = Project(
        id="project",
        name="接口算例",
        airport=Airport(id="airport", icao="DEMO", name="示例", arp=position),
        datasets=Datasets(
            obstacles=[],
            navaids=[],
            runways=[],
            fixes=[Fix(id="fix", label="示例点", position=position)],
        ),
        procedures=[
            Procedure(
                id="procedure",
                name="示例进近",
                kind="approach",
            )
        ],
    )
    return Workspace(project, tmp_path / "project.fpd.json")
