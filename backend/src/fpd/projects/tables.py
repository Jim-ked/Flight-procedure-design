"""CSV import and atomic edits share the table's field and business validation."""

import csv
import io

from pydantic import ValidationError

from fpd.model.base import find_by_id, new_id
from fpd.model.project import Project
from fpd.model.table import (
    Category,
    Datum,
    ProjectTable,
    TableError,
    TableField,
    TableRecord,
    standard_fields,
)


def validate_table(payload: dict) -> ProjectTable:
    try:
        return ProjectTable.model_validate(payload)
    except ValidationError as error:
        raise TableError("；".join(item["msg"] for item in error.errors())) from error


def read_csv(content: str) -> tuple[list[str], list[dict]]:
    reader = csv.reader(io.StringIO(content.removeprefix("\ufeff")), strict=True)
    try:
        headers = next(reader, [])
        if not headers or len(headers) != len(set(headers)) or any(not h for h in headers):
            raise TableError("表头不能为空或重复")
        rows = []
        for line, values in enumerate(reader, 2):
            if len(values) != len(headers):
                raise TableError(f"CSV 第 {line} 行：列数与表头不一致")
            rows.append(dict(zip(headers, values, strict=True)))
    except csv.Error as error:
        raise TableError(f"CSV 格式错误：{error}") from error
    if not rows:
        raise TableError("文件没有数据记录")
    return headers, rows


def import_table(project: Project, category: Category, name: str, datum: Datum,
                 content: str, fields: list[TableField], target_id: str | None) -> ProjectTable:
    if datum != project.geographic_datum:
        raise TableError("输入地理基准必须与项目一致；此处不执行基准转换")
    headers, values = read_csv(content)
    target = find_by_id(project.tables, target_id) if target_id is not None else None
    if target is not None:
        if target.category != category or fields != target.fields:
            raise TableError("追加的类别与字段定义必须与目标表一致")
    required = {field.name for field in fields}
    if set(headers) != required:
        missing, extra = required - set(headers), set(headers) - required
        raise TableError(f"CSV 字段不一致；缺少：{', '.join(sorted(missing)) or '无'}；未定义：{', '.join(sorted(extra)) or '无'}")
    records = [TableRecord(id=new_id(), values=row) for row in values]
    return validate_table({"id": target.id if target else new_id(), "name": target.name if target else name,
        "category": category, "fields": fields, "records": [*(target.records if target else []), *records]})


def store_table(project: Project, table: ProjectTable) -> None:
    index = next((i for i, current in enumerate(project.tables) if current.id == table.id), None)
    if index is None:
        project.tables.append(table)
    else:
        project.tables[index] = table
    project.__dict__.pop("grid", None)
    from fpd.projects.chart_data import sync_reference_points
    for chart in project.charts:
        sync_reference_points(project, chart)


def edit_cells(table: ProjectTable, edits: list[dict]) -> ProjectTable:
    payload = table.model_dump()
    rows = {row["id"]: row for row in payload["records"]}
    fields = {field.name for field in table.fields}
    assigned = {}
    for edit in edits:
        if edit["record_id"] not in rows:
            raise TableError("记录不存在")
        if edit["field"] not in fields:
            raise TableError(f"字段不存在：{edit['field']}")
        targets = [rows[edit["record_id"]]]
        if table.category == "runways":
            value = targets[0]["values"]
            same_runway = [r for r in rows.values() if r["values"]["runway"] == value["runway"]]
            if edit["field"] in {"longitude_deg", "latitude_deg", "elevation_m", "position_id"}:
                targets = [r for r in same_runway if r["values"]["position_id"] == value["position_id"]]
            elif edit["field"] in {"length_m", "width_m", "runway"}:
                targets = same_runway
            elif edit["field"] in {"true_bearing_deg", "magnetic_bearing_deg"}:
                targets = [r for r in same_runway if r["values"]["direction"] == value["direction"]]
        for row in targets:
            key = (row["id"], edit["field"])
            if key in assigned and assigned[key] != edit["value"]:
                raise TableError("同一位置或方向收到不同赋值，请统一后再应用")
            assigned[key] = edit["value"]
            row["values"][edit["field"]] = edit["value"]
    return validate_table(payload)


def edit_fields(table: ProjectTable, fields: list[TableField], renames: dict[str, str],
                confirm_delete: bool) -> ProjectTable:
    previous = {field.name: field for field in table.fields}
    protected = {field.name for field in standard_fields(table.category)}
    if any(old in protected for old in renames):
        raise TableError("标准字段只能调整显示名称")
    if any(old not in previous for old in renames) or len(set(renames.values())) != len(renames):
        raise TableError("字段重命名无效")
    if any(new in previous and new != old for old, new in renames.items()):
        raise TableError("目标字段名称已存在")
    reverse = {new: old for old, new in renames.items()}
    kept = {reverse.get(field.name, field.name) for field in fields}
    removed = set(previous) - kept
    if removed & protected:
        raise TableError("标准字段不能删除")
    populated = {name: sum(row.values[name] is not None for row in table.records) for name in removed}
    populated = {name: count for name, count in populated.items() if count}
    if populated and not confirm_delete:
        raise TableError("删除字段将清除已有值：" + "、".join(f"{name}（{count} 条）" for name, count in populated.items()))
    for field in fields:
        old = reverse.get(field.name, field.name)
        if old in previous and previous[old].type != field.type and any(r.values[old] is not None for r in table.records):
            raise TableError(f"字段 {old} 已有值，不能原位更换类型")
    records = [{"id": row.id, "values": {field.name: row.values.get(reverse.get(field.name, field.name))
                for field in fields}} for row in table.records]
    return validate_table({**table.model_dump(), "fields": fields, "records": records})


def table_users(project: Project, table: ProjectTable, record_ids: set[str] | None = None, *, construction_only=False) -> list[str]:
    from fpd.execution.chart_scene import chart_constructions

    if record_ids == set():
        return []
    ids = {row.id for row in table.records} if record_ids is None else record_ids
    if table.category == "runways":
        ids |= {f"{table.id}/{r.values['runway']}" for r in table.records if r.id in ids}

    def contains_reference(value: object) -> bool:
        if isinstance(value, dict):
            return (value.get("kind") in {"fix", "obstacle", "navaid", "runway"} and value.get("id") in ids
                    or any(contains_reference(item) for item in value.values()))
        if isinstance(value, list):
            return any(contains_reference(item) for item in value)
        return False

    users = [chart.name for chart in project.charts if not construction_only and any(
        ref.table_id == table.id and (record_ids is None or ref.record_ids is None or bool(set(ref.record_ids) & ids))
        for ref in chart.data_references)]
    charts = [chart for chart in project.charts if not construction_only or chart_constructions(project, chart)]
    objects = [(item, item.name) for item in [*charts, *project.procedures]]
    objects.extend((item, item.inputs.name) for item in [*project.nominal_turns, *project.wind_spirals])
    objects.extend((item, f"VOR 角容差 {item.id}") for item in project.vor_tolerances)
    for item, name in objects:
        if contains_reference(item.model_dump()):
            users.append(name)
    return users
