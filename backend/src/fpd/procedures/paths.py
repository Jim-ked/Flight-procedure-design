from typing import Literal

from fpd.model.base import find_by_id, new_id
from fpd.model.data import PointUseRef
from fpd.model.procedure import (
    AltitudeEvent,
    Constraints,
    Occurrence,
    PointUse,
    Procedure,
    ProcedurePath,
    SegmentRef,
    UseAnchor,
)


class InvalidPathEdit(ValueError):
    pass


def add_point(
    procedure: Procedure,
    path: ProcedurePath,
    position_ref: PointUseRef,
    role: str,
    constraints: Constraints,
    passing: Literal["fly_by", "fly_over"] | None = None,
    after_occurrence_id: str | None = None,
    reporting: Literal["compulsory", "on_request"] | None = None,
    annotation: str = "",
) -> Occurrence:
    insertion_index = _insertion_index(path, after_occurrence_id)
    candidate = PointUse(
        id=new_id(),
        position_ref=position_ref,
        role=role,
        passing=passing,
        reporting=reporting,
        annotation=annotation,
        constraints=constraints,
    )
    for use in procedure.point_uses:
        if (
            use.position_ref == position_ref
            and use.role == role
            and use.passing == passing
            and use.reporting == reporting
            and use.annotation == annotation
            and use.constraints == constraints
        ):
            candidate = use
            break
    else:
        procedure.point_uses.append(candidate)
    occurrence = Occurrence(id=new_id(), anchor=UseAnchor(point_use_id=candidate.id))
    path.occurrences.insert(insertion_index, occurrence)
    return occurrence


def add_event(
    path: ProcedurePath, event: AltitudeEvent, after_occurrence_id: str | None = None
) -> Occurrence:
    insertion_index = _insertion_index(path, after_occurrence_id)
    occurrence = Occurrence(id=new_id(), anchor=event)
    path.occurrences.insert(insertion_index, occurrence)
    return occurrence


def reference_point_use(
    procedure: Procedure,
    path: ProcedurePath,
    point_use_id: str,
    after_occurrence_id: str | None = None,
) -> Occurrence:
    find_by_id(procedure.point_uses, point_use_id)
    insertion_index = _insertion_index(path, after_occurrence_id)
    occurrence = Occurrence(id=new_id(), anchor=UseAnchor(point_use_id=point_use_id))
    path.occurrences.insert(insertion_index, occurrence)
    return occurrence


def reorder(path: ProcedurePath, occurrence_ids: list[str]) -> None:
    current = {occurrence.id: occurrence for occurrence in path.occurrences}
    if len(occurrence_ids) != len(current) or set(occurrence_ids) != set(current):
        raise InvalidPathEdit("新点序必须恰好包含当前每次出现的 ID，不能遗漏或重复")
    path.occurrences = [current[object_id] for object_id in occurrence_ids]


def remove_occurrence(path: ProcedurePath, occurrence_id: str) -> None:
    occurrence = find_by_id(path.occurrences, occurrence_id)
    path.occurrences.remove(occurrence)


def segments(path: ProcedurePath) -> list[SegmentRef]:
    return [
        SegmentRef(path_id=path.id, from_occurrence_id=start.id, to_occurrence_id=end.id)
        for start, end in zip(path.occurrences, path.occurrences[1:])
    ]


def _insertion_index(path: ProcedurePath, after_occurrence_id: str | None) -> int:
    # 未给插入目标时追加到末尾，不把 null 同时解释为“插到开头”。
    if after_occurrence_id is None:
        return len(path.occurrences)
    previous = find_by_id(path.occurrences, after_occurrence_id)
    return path.occurrences.index(previous) + 1
