from pathlib import Path
from typing import Literal

from pydantic import Field

from fpd.model.base import Model
from fpd.model.data import PositionRef
from fpd.model.procedure import AltitudeEvent, Constraints


class OpenProject(Model):
    path: Path


class SaveProject(Model):
    path: Path | None = None


class PointUseInput(Model):
    role: str
    passing: Literal["fly_by", "fly_over"] | None = None
    constraints: Constraints = Field(default_factory=Constraints)


class AddPoint(Model):
    position_ref: PositionRef
    use: PointUseInput
    after_occurrence_id: str | None = None


class AddEvent(Model):
    event: AltitudeEvent
    after_occurrence_id: str | None = None


class ReorderPath(Model):
    occurrence_ids: list[str]
