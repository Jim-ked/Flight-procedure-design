from fastapi import APIRouter, Response
from pydantic import Field

from fpd.execution.workspace import Workspace
from fpd.model.base import Model, find_by_id, new_id
from fpd.model.table import (
    Category,
    Cell,
    Datum,
    ProjectTable,
    TableError,
    TableField,
    standard_fields,
)
from fpd.projects.tables import (
    edit_cells,
    edit_fields,
    import_table,
    read_csv,
    store_table,
    table_users,
    validate_table,
)


class ImportInput(Model):
    category: Category
    name: str = Field(min_length=1)
    datum: Datum
    content: str
    fields: list[TableField]
    target_id: str | None = None


class InspectInput(Model):
    category: Category
    content: str


class CellEdit(Model):
    record_id: str
    field: str
    value: Cell


class FieldEdit(Model):
    fields: list[TableField]
    renames: dict[str, str] = Field(default_factory=dict)
    confirm_delete: bool = False


class TableName(Model):
    name: str = Field(min_length=1)


class RecordValues(Model):
    values: dict[str, Cell]


def create_table_router(workspace: Workspace) -> APIRouter:
    router = APIRouter(prefix="/api/project/tables")

    def table(table_id: str) -> ProjectTable:
        return find_by_id(workspace.project.tables, table_id)

    @router.get("/schema/{category}")
    async def schema(category: Category) -> list[TableField]:
        return standard_fields(category)

    @router.get("/template/{category}")
    async def template(category: Category) -> Response:
        return Response(",".join(field.name for field in standard_fields(category)) + "\r\n",
                        media_type="text/csv; charset=utf-8")

    @router.post("/inspect")
    async def inspect(request: InspectInput) -> dict:
        headers, rows = read_csv(request.content)
        standard = {field.name: field for field in standard_fields(request.category)}
        return {"headers": headers, "rows": rows[:20], "count": len(rows),
                "fields": [standard.get(name) for name in headers],
                "missing": sorted(set(standard) - set(headers))}

    @router.post("/preview")
    async def preview(request: ImportInput) -> dict:
        candidate = import_table(workspace.project, **request.model_dump(exclude={"fields"}), fields=request.fields)
        return {"records": candidate.records[-20:], "total": len(candidate.records)}

    @router.post("/import", status_code=201)
    async def commit_import(request: ImportInput) -> ProjectTable:
        candidate = import_table(workspace.project, **request.model_dump(exclude={"fields"}), fields=request.fields)
        store_table(workspace.project, candidate)
        return candidate

    @router.patch("/{table_id}/records")
    async def patch_records(table_id: str, edits: list[CellEdit]) -> ProjectTable:
        source = table(table_id)
        spatial_fields = {"longitude_deg", "latitude_deg", "elevation_m", "antenna_elevation_m", "facility_type",
                          "runway", "direction", "position_id", "role", "length_m", "width_m",
                          "true_bearing_deg", "magnetic_bearing_deg"}
        changed_ids = {edit.record_id for edit in edits if edit.field in spatial_fields}
        users = table_users(workspace.project, source, changed_ids, construction_only=True)
        if users:
            raise TableError("这些记录已用于构造，请先解除使用：" + "、".join(users))
        candidate = edit_cells(source, [edit.model_dump() for edit in edits])
        store_table(workspace.project, candidate)
        return candidate

    @router.post("/{table_id}/records", status_code=201)
    async def add_record(table_id: str, request: RecordValues) -> ProjectTable:
        source = table(table_id)
        candidate = validate_table({**source.model_dump(), "records": [*source.records,
            {"id": new_id(), "values": request.values}]})
        store_table(workspace.project, candidate)
        return candidate

    @router.put("/{table_id}/fields")
    async def patch_fields(table_id: str, request: FieldEdit) -> ProjectTable:
        candidate = edit_fields(table(table_id), request.fields, request.renames, request.confirm_delete)
        store_table(workspace.project, candidate)
        return candidate

    @router.patch("/{table_id}")
    async def rename(table_id: str, request: TableName) -> ProjectTable:
        candidate = validate_table({**table(table_id).model_dump(), "name": request.name})
        store_table(workspace.project, candidate)
        return candidate

    @router.delete("/{table_id}", status_code=204)
    async def remove(table_id: str) -> None:
        source = table(table_id)
        users = table_users(workspace.project, source)
        if users:
            raise TableError("数据仍被使用：" + "、".join(users))
        workspace.project.tables.remove(source)
        workspace.project.__dict__.pop("grid", None)

    @router.post("/{table_id}/remove-records")
    async def remove_records(table_id: str, ids: list[str]) -> ProjectTable:
        source = table(table_id)
        for record_id in ids:
            find_by_id(source.records, record_id)
        users = table_users(workspace.project, source, set(ids))
        if users:
            raise TableError("记录仍被使用：" + "、".join(users))
        candidate = validate_table({**source.model_dump(), "records": [r for r in source.records if r.id not in ids]})
        store_table(workspace.project, candidate)
        return candidate

    return router
