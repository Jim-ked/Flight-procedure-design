from pathlib import Path
from tempfile import NamedTemporaryFile

from fpd.model.project import Project


def load_project(path: Path) -> Project:
    return Project.model_validate_json(path.read_text(encoding="utf-8"))


def save_project(project: Project, path: Path) -> None:
    content = project.model_dump_json(indent=2)
    temporary = NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, prefix=f".{path.name}.", delete=False
    )
    temporary_path = Path(temporary.name)
    try:
        with temporary:
            temporary.write(content + "\n")
        temporary_path.replace(path)
    finally:
        temporary_path.unlink(missing_ok=True)
