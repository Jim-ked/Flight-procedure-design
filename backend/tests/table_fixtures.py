"""Build current table-format fixtures for the existing method regression cases."""

from fpd.model.data import Fix, Navaid, Obstacle, Runway
from fpd.model.table import ProjectTable, TableRecord, standard_fields


def add_record(project, record):
    category = {Fix: 'fixes', Navaid: 'navaids', Obstacle: 'obstacles', Runway: 'runways'}[type(record)]
    if category == 'runways':
        rows = []
        positions = {p.id: p for p in record.positions}
        for direction in record.directions:
            for role, position_id in [('threshold', direction.threshold_id), ('physical_end', direction.physical_end_id), ('der', direction.departure_end_id)]:
                point = positions[position_id]
                values = dict(external_id=f'{direction.id}:{role}', runway=record.id, direction=direction.id,
                    position_id=point.id, role=role, latitude_deg=point.position.latitude_deg, longitude_deg=point.position.longitude_deg,
                    elevation_m=point.elevation_m, length_m=record.length_m, width_m=record.width_m,
                    true_bearing_deg=direction.true_bearing_deg, magnetic_bearing_deg=direction.magnetic_bearing_deg)
                rows.append(TableRecord(id=f'{record.id}:{direction.id}:{role}', values=values))
    else:
        values = dict(external_id=record.id, latitude_deg=record.position.latitude_deg, longitude_deg=record.position.longitude_deg)
        if category == 'fixes':
            values['name'] = record.label
        elif category == 'navaids':
            values.update(name=record.name, ident=record.ident, facility_type=record.facility_type,
                frequency=record.frequency['value'] if record.frequency else None,
                frequency_unit=record.frequency['unit'] if record.frequency else None,
                channel=record.channel, antenna_elevation_m=record.dme_antenna_elevation_m)
        else:
            values.update(name=record.name, top_elevation_m=record.top_elevation_m,
                ground_elevation_m=record.ground_elevation_m, own_height_m=record.own_height_m)
        rows = [TableRecord(id=record.id, values=values)]
    table = ProjectTable(id=f'test-{category}-{record.id}', name=category, category=category,
                         fields=standard_fields(category), records=rows)
    project.tables.append(table)
    project.__dict__.pop('grid', None)
    return table


def first_row(project, category):
    return next(t for t in project.tables if t.category == category).records[0].values
