import pytest

from fpd.model.base import MissingObject
from fpd.model.data import RecordRef
from fpd.model.procedure import AltitudeEvent, Constraints
from fpd.procedures.paths import InvalidPathEdit, segments


def add_point(workspace, role="IF", **kwargs):
    workspace.add_point(
        "procedure", "path", RecordRef(kind="fix", id="fix"), role, Constraints(), **kwargs
    )


def test_repeated_point_shares_use_but_not_occurrence(workspace):
    add_point(workspace)
    add_point(workspace)
    add_point(workspace, role="FAF")
    procedure = workspace.procedure("procedure")
    first, repeated, changed_role = workspace.path("procedure", "path").occurrences
    assert first.id != repeated.id
    assert first.anchor == repeated.anchor
    assert changed_role.anchor != first.anchor
    assert len(procedure.point_uses) == 2
    assert len(workspace.project.datasets.fixes) == 1


def test_reorder_and_remove_keep_occurrence_identity(workspace):
    add_point(workspace)
    workspace.add_event("procedure", "path", AltitudeEvent(altitude_m=2000))
    add_point(workspace)
    path = workspace.path("procedure", "path")
    first, event, last = path.occurrences
    workspace.reorder("procedure", "path", [last.id, first.id, event.id])
    assert [(s.from_occurrence_id, s.to_occurrence_id) for s in segments(path)] == [
        (last.id, first.id),
        (first.id, event.id),
    ]
    assert event.anchor.model_dump() == {
        "kind": "altitude_event",
        "altitude_m": 2000,
        "relation": "at_or_above",
    }
    workspace.remove_occurrence("procedure", "path", first.id)
    assert [item.id for item in path.occurrences] == [last.id, event.id]
    assert len(workspace.project.datasets.fixes) == 1


def test_missing_insertion_target_does_not_create_point_use(workspace):
    with pytest.raises(MissingObject):
        add_point(workspace, after_occurrence_id="missing")
    assert workspace.procedure("procedure").point_uses == []
    assert workspace.path("procedure", "path").occurrences == []


@pytest.mark.parametrize("edit", ["omit", "duplicate"])
def test_invalid_reorder_does_not_change_path(workspace, edit):
    add_point(workspace)
    add_point(workspace)
    ids = [occurrence.id for occurrence in workspace.path("procedure", "path").occurrences]
    invalid_order = ids[:1] if edit == "omit" else [ids[0], ids[0]]
    before = workspace.project.model_dump()
    with pytest.raises(InvalidPathEdit):
        workspace.reorder("procedure", "path", invalid_order)
    assert workspace.project.model_dump() == before
