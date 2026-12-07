from pathlib import Path

import pytest

from fpd.model.data import RecordRef
from fpd.model.procedure import AltitudeEvent, Constraints
from fpd.projects.storage import load_project


def test_save_reopen_preserves_positions_references_and_published_values(workspace):
    workspace.add_point("procedure", "path", RecordRef(kind="fix", id="fix"), "IF", Constraints())
    workspace.add_event("procedure", "path", AltitudeEvent(altitude_m=2000))
    workspace.save()
    restored = load_project(workspace.file_path)
    assert restored.model_dump() == workspace.project.model_dump()
    assert restored.datasets.fixes[0].position.latitude_deg == 0
    assert restored.datasets.fixes[0].position.longitude_deg == 12.34567891
    assert restored.airport.source_horizontal_datum is None


def test_failed_replace_preserves_existing_file(workspace, monkeypatch):
    workspace.save()
    previous = workspace.file_path.read_bytes()
    workspace.project.name = "修改后的名称"

    def fail_replace(self, target):
        raise PermissionError("目标文件被占用")

    monkeypatch.setattr(Path, "replace", fail_replace)
    with pytest.raises(PermissionError):
        workspace.save()
    assert workspace.file_path.read_bytes() == previous
    assert list(workspace.file_path.parent.iterdir()) == [workspace.file_path]
