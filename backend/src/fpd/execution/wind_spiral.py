from fpd.methods.performance import calculate_turn
from fpd.methods.wind_spiral import construct_spiral
from fpd.model.performance import TurnInput
from fpd.model.project import Project
from fpd.model.wind_spiral import SingleSpiral, SingleSpiralInput
from fpd.projects.references import resolve_drawing_xy
from fpd.spatial.project_projection import ProjectProjection


def calculate_spiral(project: Project, object_id: str, inputs: SingleSpiralInput) -> SingleSpiral:
    frame = ProjectProjection(project.airport.arp)
    start = resolve_drawing_xy(project, inputs.start, frame)
    direction = resolve_drawing_xy(project, inputs.direction_point, frame)
    performance = calculate_turn(
        TurnInput(
            ias_kt=inputs.ias_kt,
            altitude_m=inputs.altitude_m,
            isa_deviation_c=inputs.isa_deviation_c,
            bank_deg=inputs.bank_deg,
            wind_kt=inputs.wind_kt,
        )
    )
    result = construct_spiral(start, direction, inputs, performance, frame.description)
    return SingleSpiral(id=object_id, inputs=inputs, result=result)
