from fastapi import APIRouter

from fpd.execution import coordinates
from fpd.execution.workspace import Workspace
from fpd.model.coordinates import (
    GeodesicDirectInput,
    GeodesicInverseInput,
    GeodesicResult,
    LocalCoordinateResult,
    LocalForwardInput,
    LocalInverseInput,
)


def create_coordinate_router(workspace: Workspace) -> APIRouter:
    router = APIRouter(prefix="/api/coordinates", tags=["coordinates"])

    @router.post("/local-forward", operation_id="coordinates.local_forward")
    async def local_forward(inputs: LocalForwardInput) -> LocalCoordinateResult:
        return coordinates.local_forward(workspace.project, inputs)

    @router.post("/local-inverse", operation_id="coordinates.local_inverse")
    async def local_inverse(inputs: LocalInverseInput) -> LocalCoordinateResult:
        return coordinates.local_inverse(workspace.project, inputs)

    @router.post("/geodesic-direct", operation_id="coordinates.geodesic_direct")
    async def geodesic_direct(inputs: GeodesicDirectInput) -> GeodesicResult:
        return coordinates.geodesic_direct(workspace.project, inputs)

    @router.post("/geodesic-inverse", operation_id="coordinates.geodesic_inverse")
    async def geodesic_inverse(inputs: GeodesicInverseInput) -> GeodesicResult:
        return coordinates.geodesic_inverse(workspace.project, inputs)

    return router
