from pathlib import Path

from fpd.model.base import Model
from fpd.model.data import PositionRef
from fpd.model.procedure import AltitudeEvent, PointUseProperties


class OpenProject(Model):
    path: Path


class SaveProject(Model):
    path: Path | None = None


class AddPoint(Model):
    position_ref: PositionRef
    use: PointUseProperties
    after_occurrence_id: str | None = None


class ReferencePointUse(Model):
    point_use_id: str
    after_occurrence_id: str | None = None


class AddEvent(Model):
    event: AltitudeEvent
    after_occurrence_id: str | None = None


class ReorderPath(Model):
    occurrence_ids: list[str]
