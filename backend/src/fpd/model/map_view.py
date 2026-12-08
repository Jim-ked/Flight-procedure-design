from pydantic import Field

from fpd.model.base import Model
from fpd.model.map import XY


class LayerStyle(Model):
    visible: bool = True
    labels: bool = True
    color: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")


class Camera(Model):
    center: XY
    resolution: float = Field(gt=0)


class MapViewSettings(Model):
    layers: dict[str, LayerStyle] = Field(default_factory=dict)
    camera: Camera | None = None
