from fastapi import APIRouter

from fpd.execution import coordinates
from fpd.execution.workspace import Workspace
from fpd.model.coordinates import (
    GeodesicDirectInput,
    GeodesicInverseInput,
    GeodesicResult,
    ProjectionCoordinateResult,
    ProjectionForwardInput,
    ProjectionInverseInput,
)


def create_coordinate_router(workspace: Workspace) -> APIRouter:
    router = APIRouter(prefix="/api/coordinates", tags=["coordinates"])

    @router.post("/projection-forward", operation_id="coordinates.projection_forward")
    async def projection_forward(inputs: ProjectionForwardInput) -> ProjectionCoordinateResult:
        return coordinates.projection_forward(workspace.project, inputs)

    @router.post("/projection-inverse", operation_id="coordinates.projection_inverse")
    async def projection_inverse(inputs: ProjectionInverseInput) -> ProjectionCoordinateResult:
        return coordinates.projection_inverse(workspace.project, inputs)

    @router.post("/geodesic-direct", operation_id="coordinates.geodesic_direct")
    async def geodesic_direct(inputs: GeodesicDirectInput) -> GeodesicResult:
        return coordinates.geodesic_direct(workspace.project, inputs)

    @router.post("/geodesic-inverse", operation_id="coordinates.geodesic_inverse")
    async def geodesic_inverse(inputs: GeodesicInverseInput) -> GeodesicResult:
        return coordinates.geodesic_inverse(workspace.project, inputs)

    return router
