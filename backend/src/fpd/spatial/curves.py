from math import cos, sin

from fpd.model.map import XY


def polar(center: XY, radius: float, angle: float) -> XY:
    return center[0] + radius * cos(angle), center[1] + radius * sin(angle)
