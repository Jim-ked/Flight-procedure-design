from fpd.model.base import Model
from fpd.model.map import XY


class Line(Model):
    start: XY
    end: XY


class Circle(Model):
    center: XY
    radius_m: float


class Arc(Circle):
    start_angle_deg: float
    sweep_deg: float
