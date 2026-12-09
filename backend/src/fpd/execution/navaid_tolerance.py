from fpd.methods.navaid_tolerance import NavaidToleranceInputError, vor_angular_tolerance
from fpd.model.base import find_by_id
from fpd.model.navaid_tolerance import VorAngularInput, VorAngularPreview
from fpd.model.project import Project
from fpd.projects.references import resolve_position
from fpd.spatial.project_projection import ProjectProjection


def preview_vor_angular(project: Project, inputs: VorAngularInput) -> VorAngularPreview:
    station = find_by_id(project.datasets.navaids, inputs.station.id)
    if station.facility_type not in ("VOR", "VOR/DME"):
        raise NavaidToleranceInputError("本方法只接受 VOR 或 VOR/DME 导航台")
    frame = ProjectProjection(project.airport.arp)
    return VorAngularPreview(
        inputs=inputs,
        frame=frame.description,
        result=vor_angular_tolerance(
            frame.project(station.position),
            frame.project(resolve_position(project, inputs.target)),
            inputs.provides_track_guidance,
        ),
    )
