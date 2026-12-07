from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from fpd.model.base import find_by_id
from fpd.model.data import PositionRef
from fpd.model.procedure import AltitudeEvent, Constraints, Procedure, ProcedurePath
from fpd.model.project import Project
from fpd.procedures import paths
from fpd.projects.references import resolve_position
from fpd.projects.storage import load_project, save_project


@dataclass
class Workspace:
    project: Project
    file_path: Path

    def open(self, file_path: Path) -> Project:
        project = load_project(file_path)
        self.project = project
        self.file_path = file_path
        return project

    def save(self, file_path: Path | None = None) -> Path:
        target = self.file_path if file_path is None else file_path
        save_project(self.project, target)
        self.file_path = target
        return target

    def procedure(self, procedure_id: str) -> Procedure:
        return find_by_id(self.project.procedures, procedure_id)

    def path(self, procedure_id: str, path_id: str) -> ProcedurePath:
        return find_by_id(self.procedure(procedure_id).paths, path_id)

    def add_point(
        self,
        procedure_id: str,
        path_id: str,
        position_ref: PositionRef,
        role: str,
        constraints: Constraints,
        passing: Literal["fly_by", "fly_over"] | None = None,
        after_occurrence_id: str | None = None,
    ) -> None:
        resolve_position(self.project, position_ref)
        paths.add_point(
            self.procedure(procedure_id),
            self.path(procedure_id, path_id),
            position_ref,
            role,
            constraints,
            passing,
            after_occurrence_id,
        )

    def add_event(
        self,
        procedure_id: str,
        path_id: str,
        event: AltitudeEvent,
        after_occurrence_id: str | None = None,
    ) -> None:
        paths.add_event(self.path(procedure_id, path_id), event, after_occurrence_id)

    def reorder(self, procedure_id: str, path_id: str, occurrence_ids: list[str]) -> None:
        paths.reorder(self.path(procedure_id, path_id), occurrence_ids)

    def remove_occurrence(self, procedure_id: str, path_id: str, occurrence_id: str) -> None:
        paths.remove_occurrence(self.path(procedure_id, path_id), occurrence_id)
