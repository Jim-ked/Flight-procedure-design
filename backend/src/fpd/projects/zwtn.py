"""Prepare the selected ZWTN source for development; never load it as default project data."""

import json
from pathlib import Path

from fpd.model.base import new_id
from fpd.model.data import Airport, Position
from fpd.model.project import Project
from fpd.model.table import Datum, ProjectTable, TableRecord, standard_fields


def zwtn_tables(data: dict) -> list[ProjectTable]:
    tables = []

    def add(category, name, values, fields=None):
        schema = standard_fields(category) if fields is None else fields
        tables.append(ProjectTable(id=new_id(), name=name, category=category, fields=schema,
            records=[TableRecord(id=new_id(), values=row) for row in values]))

    def location(row):
        return {key: row[key] for key in ('longitude_deg', 'latitude_deg')}

    add('fixes', 'ZWTN 01W 定位点', [dict(external_id=row['id'], name=row['display_label'], **location(row['position']))
        for row in data['fixes'] if any(s['file'] == 'zwtn-01w.pdf' for s in row['sources'])])
    obstacle_groups = {'within_15km': 'ZWTN 15 km 内障碍物', '15_to_50km': 'ZWTN 15–50 km 障碍物'}
    for group in dict.fromkeys(row['source_group'] for row in data['obstacles']):
        add('obstacles', obstacle_groups[group], [dict(external_id=row['ident'], name=row['name'],
            top_elevation_m=row['published_elevation_m'], ground_elevation_m=row['ground_elevation_m'],
            own_height_m=row['own_height_m'], **location(row['position']))
            for row in data['obstacles'] if row['source_group'] == group])
    add('navaids', 'ZWTN 导航台', [dict(external_id=row['id'], name=row['name'], ident=row['ident'],
        facility_type=row['type_as_published'], frequency=row['frequency_published']['value'] if row['frequency_published'] else None,
        frequency_unit=row['frequency_published']['unit'] if row['frequency_published'] else None,
        channel=row['channel'], antenna_elevation_m=row['dme_antenna_elevation_m'],
        **location(row['position'])) for row in data['navaids']])
    positions = []
    for runway in data['runways']:
        for direction in runway['directions']:
            # The prepared ZWTN source explicitly identifies shared thresholds/physical ends.
            # This relationship is source-specific and is not inferred by the generic importer.
            for role, position_key, position_id, elevation in (
                ('threshold', 'threshold_position', 'THR:' + direction['designator'], direction['threshold_elevation_m']),
                ('physical_end', 'physical_end_position', 'THR:' + direction['designator'], direction['threshold_elevation_m']),
                ('der', 'departure_end_position', direction['departure_end_ref'], direction['departure_end_elevation_m']),
            ):
                positions.append(dict(external_id=f"{runway['id']}:{direction['designator']}:{role}",
                    runway=runway['id'], direction=direction['designator'], position_id=position_id, role=role,
                    **location(direction[position_key]), elevation_m=elevation,
                    length_m=runway['length_m'], width_m=runway['width_m'],
                    true_bearing_deg=direction['true_bearing_deg'], magnetic_bearing_deg=direction['magnetic_bearing_deg']))
    add('runways', 'ZWTN 跑道位置', positions)
    return tables


def import_zwtn(path: Path, geographic_datum: Datum) -> Project:
    data = json.loads(path.read_text(encoding='utf-8-sig'))
    airport = data['airport']
    return Project(id=new_id(), name=f"{airport['icao']} 开发工程", geographic_datum=geographic_datum,
        airport=Airport(id=new_id(), icao=airport['icao'], name=airport['name'],
            arp=Position(latitude_deg=airport['arp']['latitude_deg'], longitude_deg=airport['arp']['longitude_deg'],
                         definition={'kind': 'coordinate'}),
            elevation_m=airport['elevation_m'], magnetic_variation_deg_east=airport['magnetic_variation_deg_east'],
            source_vertical_datum=data['vertical_datum']), tables=zwtn_tables(data))
