from fpd.model.base import find_by_id, new_id
from fpd.model.data import ChartRecordRef
from fpd.model.procedure import ChartDataReference, ChartPoint
from fpd.model.table import TableError
from fpd.projects.tool_points import point_users


def reference_records(project, reference):
    table = find_by_id(project.tables, reference.table_id)
    if reference.record_ids is None:
        return table.records
    return [find_by_id(table.records, record_id) for record_id in reference.record_ids]


def sync_reference_points(project, chart):
    for reference in chart.data_references:
        table = find_by_id(project.tables, reference.table_id)
        if table.category not in ('fixes', 'navaids'):
            continue
        kind = {'fixes': 'fix', 'navaids': 'navaid'}[table.category]
        for record in reference_records(project, reference):
            source = ChartRecordRef(kind=kind, id=record.id)
            if not any(point.position_ref == source for point in chart.points):
                chart.points.append(ChartPoint(id=new_id(), position_ref=source))


def add_reference(project, chart, incoming: ChartDataReference):
    reference_records(project, incoming)
    existing = next((r for r in chart.data_references if r.table_id == incoming.table_id), None)
    if incoming.record_ids == []:
        raise TableError('请选择记录，或明确选择整表引用')
    if existing is None:
        incoming.record_ids = list(dict.fromkeys(incoming.record_ids)) if incoming.record_ids is not None else None
        chart.data_references.append(incoming)
    elif existing.record_ids is not None:
        existing.record_ids = None if incoming.record_ids is None else list(dict.fromkeys([*existing.record_ids, *incoming.record_ids]))
    sync_reference_points(project, chart)


def remove_reference(project, chart, table_id, record_ids=None):
    reference = next((r for r in chart.data_references if r.table_id == table_id), None)
    if reference is None:
        raise TableError('本图未引用该表')
    records = reference_records(project, reference)
    ids = {row.id for row in records} if record_ids is None else set(record_ids)
    if not ids <= {row.id for row in records}:
        raise TableError('所选记录不在本图引用中')
    points = [p for p in chart.points if getattr(p.position_ref, 'id', None) in ids]
    for point in points:
        programs = [p.name for p in project.procedures if p.chart_id == chart.id and any(u.chart_point_id == point.id for u in p.point_sequence)]
        if programs or point_users(project, chart.id, point.id):
            raise TableError('本图用点仍被程序或构造使用，请先解除使用')
    chart.points = [p for p in chart.points if p not in points]
    remaining = [row.id for row in records if row.id not in ids]
    if remaining:
        reference.record_ids = remaining
    else:
        chart.data_references.remove(reference)


def chart_data_view(project, chart):
    sync_reference_points(project, chart)
    result = []
    for reference in chart.data_references:
        table = find_by_id(project.tables, reference.table_id)
        rows = []
        for record in reference_records(project, reference):
            point = next((p for p in chart.points if getattr(p.position_ref, 'id', None) == record.id), None)
            rows.append({'id': record.id, 'values': record.values, 'point': point})
        result.append({'table_id': table.id, 'name': table.name, 'category': table.category,
                       'mode': 'all' if reference.record_ids is None else 'selected',
                       'fields': table.fields, 'records': rows})
    return result
