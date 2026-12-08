from math import ceil, pi, sqrt

from pyproj import Transformer

from fpd.model.geometry import Line
from fpd.model.map import XY, DisplayFrame, MapSpiral
from fpd.model.wind_spiral import SingleSpiral
from fpd.spatial.curves import polar
from fpd.spatial.nominal_display import sample_line
from fpd.spatial.wind_spiral import sample_spiral


def display_spiral(spiral: SingleSpiral, frame: DisplayFrame) -> MapSpiral:
    result = spiral.result
    transformer = Transformer.from_crs(
        result.frame.proj_definition, frame.proj_definition, always_xy=True
    )

    def transform(points: list[XY]) -> list[XY]:
        return [transformer.transform(*point, errcheck=True) for point in points]

    def edge(points: list[XY] | None) -> list[XY] | None:
        if points is None:
            return None
        sampled = [points[0]]
        for start, end in zip(points, points[1:]):
            sampled.extend(sample_line(Line(start=start, end=end))[1:])
        return transform(sampled)

    circle_points = None
    if result.base_circle is not None:
        circle = result.base_circle
        steps = max(4, ceil(2 * pi / sqrt(8 * 0.25 / circle.radius_m)))
        circle_points = transform(
            [polar(circle.center, circle.radius_m, 2 * pi * i / steps) for i in range(steps + 1)]
        )
    points = sample_spiral(result.curve)
    return MapSpiral(
        id=spiral.id,
        label=spiral.inputs.name,
        coordinates=transform(points),
        key_points=transform([points[0], points[-1]]),
        base_circle=circle_points,
        start_edge=edge(result.start_edge),
        end_edge=edge(result.end_edge),
    )
