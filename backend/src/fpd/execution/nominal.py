from fpd.methods.nominal import construct_turn
from fpd.methods.performance import calculate_turn
from fpd.model.nominal import AngleEnd, NominalInput, NominalResult, NominalTurn
from fpd.model.performance import TurnInput
from fpd.model.project import Project
from fpd.projects.references import resolve_position
from fpd.spatial.local_frame import LocalFrame


def calculate_nominal(project: Project, object_id: str, inputs: NominalInput) -> NominalTurn:
    turn = resolve_position(project, inputs.turn_point)
    frame = LocalFrame(turn, frame_id=f"turn:{object_id}")
    start = frame.project(resolve_position(project, inputs.start))
    performance = calculate_turn(
        TurnInput(
            ias_kt=inputs.ias_kt,
            altitude_m=inputs.altitude_m,
            isa_deviation_c=inputs.isa_deviation_c,
            bank_deg=inputs.bank_deg,
        )
    )
    ending = inputs.end
    geometry = construct_turn(
        start,
        (0, 0),
        performance.radius_m,
        inputs.turn_direction,
        angle_deg=ending.angle_deg if isinstance(ending, AngleEnd) else None,
        exit_point=None
        if isinstance(ending, AngleEnd)
        else frame.project(resolve_position(project, ending.exit_point)),
    )
    return NominalTurn(
        id=object_id,
        inputs=inputs,
        result=NominalResult(
            frame=frame.description,
            geometry=geometry,
            performance=performance,
        ),
    )
