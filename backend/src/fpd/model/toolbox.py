from typing import Literal

from pydantic import Field

from fpd.model.base import Model


class ToolAction(Model):
    method_id: str
    label: str
    output: Literal["values", "coordinates", "nominal_track", "construction"]
    operations: dict[str, str]
    position_inputs: list[str] = Field(default_factory=list)


class Tool(Model):
    id: str
    label: str
    responsibility: Literal["calculation", "design", "assessment", "display", "construction"]
    status: Literal["ready", "partial", "planned"] = "planned"
    actions: list[ToolAction] = Field(default_factory=list)


class ToolGroup(Model):
    id: str
    label: str
    tools: list[Tool]


class ToolOperation(Model):
    http_method: str
    path: str
    openapi_ref: str


class ToolDetail(Model):
    tool: Tool
    operations: dict[str, ToolOperation]
