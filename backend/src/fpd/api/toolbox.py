from fastapi import APIRouter, FastAPI

from fpd.execution.toolbox import GROUPS, get_tool
from fpd.model.toolbox import ToolDetail, ToolGroup, ToolOperation


def create_toolbox_router(app: FastAPI) -> APIRouter:
    router = APIRouter(prefix="/api/tools", tags=["toolbox"])

    @router.get("")
    async def catalog() -> list[ToolGroup]:
        return GROUPS

    @router.get("/{tool_id}")
    async def detail(tool_id: str) -> ToolDetail:
        tool = get_tool(tool_id)
        routes = {
            operation["operationId"]: (path, method)
            for path, methods in app.openapi()["paths"].items()
            for method, operation in methods.items()
        }
        operations = {}
        for action in tool.actions:
            for operation_id in action.operations.values():
                path, method = routes[operation_id]
                pointer = path.replace("~", "~0").replace("/", "~1")
                operations[operation_id] = ToolOperation(
                    http_method=method.upper(),
                    path=path,
                    openapi_ref=f"/openapi.json#/paths/{pointer}/{method}",
                )
        return ToolDetail(tool=tool, operations=operations)

    return router
