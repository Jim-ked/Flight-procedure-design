from pathlib import Path

from fpd.model.base import Model


class OpenProject(Model):
    path: Path


class SaveProject(Model):
    path: Path | None = None
