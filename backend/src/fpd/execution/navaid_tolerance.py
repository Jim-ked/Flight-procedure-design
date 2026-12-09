from fpd.methods.navaid_tolerance import (
    NavaidToleranceInputError,
    dme_distance_tolerance,
    dme_slant_correction,
    vor_angular_tolerance,
    vor_dme_homing_fix,
)
from fpd.model.base import find_by_id
from fpd.model.data import ChartPointInput, Navaid
from fpd.model.map import MapVorTolerance
from fpd.model.navaid_tolerance import (
    DmeDistanceCalculation,
    DmeDistanceInput,
    DmeSlantCorrectionCalculation,
    DmeSlantCorrectionInput,
    VorAngularConstruction,
    VorAngularInput,
    VorAngularPreview,
    VorDmeHomingFixPreview,
)
from fpd.model.project import Project
from fpd.projects.references import position_label, resolve_position
from fpd.spatial.project_projection import ProjectProjection


def _dme_station(project: Project, station_id: str) -> Navaid:
    station = find_by_id(project.datasets.navaids, station_id)
    if station.facility_type not in ("DME", "VOR/DME"):
        raise NavaidToleranceInputError("本方法只接受 DME 或 VOR/DME 导航台")
    return station


def calculate_dme_distance(project: Project, inputs: DmeDistanceInput) -> DmeDistanceCalculation:
    _dme_station(project, inputs.station.id)
    return DmeDistanceCalculation(inputs=inputs, result=dme_distance_tolerance(inputs.slant_range_m))


def calculate_dme_slant_correction(
    project: Project, inputs: DmeSlantCorrectionInput,
) -> DmeSlantCorrectionCalculation:
    station = _dme_station(project, inputs.station.id)
    if station.dme_antenna_elevation_m is None:
        raise NavaidToleranceInputError("导航台缺少 DME 天线标高，无法进行斜距改正")
    return DmeSlantCorrectionCalculation(
        inputs=inputs, result=dme_distance_tolerance(inputs.slant_range_m),
        correction=dme_slant_correction(
            inputs.slant_range_m, inputs.aircraft_altitude_m, station.dme_antenna_elevation_m,
        ),
    )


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


def preview_vor_dme_homing_fix(
    project: Project, inputs: DmeSlantCorrectionInput,
) -> VorDmeHomingFixPreview:
    station = find_by_id(project.datasets.navaids, inputs.station.id)
    if station.facility_type != "VOR/DME":
        raise NavaidToleranceInputError("本方法只接受同址 VOR/DME 导航台")
    calculation = calculate_dme_slant_correction(project, inputs)
    return VorDmeHomingFixPreview(
        inputs=inputs, distance_tolerance=calculation.result, correction=calculation.correction,
        result=vor_dme_homing_fix(
            calculation.correction.horizontal_range_m, calculation.result.tolerance_m,
        ),
    )


def calculate_vor_construction(
    project: Project, object_id: str, inputs: VorAngularInput, chart_id: str | None,
) -> VorAngularConstruction:
    if chart_id is not None:
        find_by_id(project.charts, chart_id)
    if isinstance(inputs.target, ChartPointInput) and inputs.target.chart_id != chart_id:
        raise NavaidToleranceInputError("本图用点只能用于所属航图的角容差构造")
    preview = preview_vor_angular(project, inputs)
    return VorAngularConstruction(id=object_id, chart_id=chart_id, **preview.model_dump())


def vor_label(project: Project, construction: VorAngularConstruction) -> str:
    inputs = construction.inputs
    return f"{position_label(project, inputs.station)} → {position_label(project, inputs.target)}"


def map_vor_construction(project: Project, construction: VorAngularConstruction) -> MapVorTolerance:
    result = construction.result
    return MapVorTolerance(
        id=construction.id, label=vor_label(project, construction), chart_id=construction.chart_id,
        reference_axis=[result.reference_axis.start, result.reference_axis.end],
        boundaries=[[line.start, line.end] for line in (result.left_boundary, result.right_boundary)],
    )
