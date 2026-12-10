from math import hypot

from fpd.model.table import TableError
from fpd.projects.chart_data import chart_data_view
from fpd.projects.tool_points import point_users
from fpd.spatial.chart_projection import ChartProjection


def chart_constructions(project, chart):
    owners = {p.id for p in project.procedures if p.chart_id == chart.id}
    return (any(leg.definition is not None for leg in chart.legs) or bool(chart.departure_tps)
            or any(item.procedure_id in owners for item in [*project.nominal_turns, *project.wind_spirals])
            or any(item.chart_id == chart.id for item in project.vor_tolerances)
            or any(point_users(project, chart.id, point.id) for point in chart.points))


def chart_scene(project, chart):
    tables = chart_data_view(project, chart)
    projection = ChartProjection(project.geographic_datum, chart.coordinates.epsg) if chart.coordinates else None
    if projection and chart_constructions(project, chart):
        raise TableError('本图工具成果尚未接入航图坐标，不能与引用图层混用')
    layers = []
    colors = {'fixes': '#146bc2', 'navaids': '#146bc2', 'obstacles': '#687b84', 'runways': '#526570'}
    for table in tables:
        category = table['category']
        items, positions = [], {}
        for row in table['records']:
            values, point = row['values'], row['point']
            xy = projection.project(values['longitude_deg'], values['latitude_deg']) if projection else None
            row['xy'] = xy
            if category == 'runways':
                key = (values['runway'], values['position_id'])
                if key in positions:
                    continue
                positions[key] = row
                label = values['runway'] + ' · ' + values['position_id']
            else:
                label = values['name']
            item = {'id': point.id if point else row['id'], 'label': label, 'xy': xy, 'record_id': row['id']}
            if point:
                item.update(passing=point.passing, reporting=point.reporting, annotation=point.annotation,
                            positionKind=point.position_ref.kind,
                            reference={'kind': 'chart_point', 'chart_id': chart.id, 'point_id': point.id})
            items.append(item)
        outlines = []
        if category == 'runways' and projection:
            for runway in {r['values']['runway'] for r in table['records']}:
                ends = {r['values']['position_id']: r for r in table['records']
                        if r['values']['runway'] == runway and r['values']['role'] == 'physical_end'}
                if len(ends) != 2:
                    continue
                first, second = ends.values()
                a, b = first['xy'], second['xy']
                dx, dy = b[0] - a[0], b[1] - a[1]
                length = hypot(dx, dy)
                if length == 0:
                    raise TableError('跑道两个物理端不能重合')
                scale = first['values']['width_m'] / (2 * length)
                nx, ny = -dy * scale, dx * scale
                ring = [(a[0]+nx, a[1]+ny), (a[0]-nx, a[1]-ny), (b[0]-nx, b[1]-ny), (b[0]+nx, b[1]+ny)]
                outlines.append({'id': table['table_id'] + ':' + runway, 'label': runway, 'ring': [*ring, ring[0]]})
        layers.append({'id': 'reference:' + table['table_id'], 'tableId': table['table_id'], 'name': table['name'],
                       'group': '引用数据', 'dataset': 'chart_points' if category == 'fixes' else category,
                       'category': category, 'chartId': chart.id, 'visible': True, 'color': colors[category],
                       'items': items, 'outlines': outlines})
    arp = project.airport.arp
    return {'frame': projection.frame if projection else None, 'tables': tables, 'reference_layers': layers,
            'arp': {'id': project.airport.id, 'label': 'ARP', 'xy': projection.project(arp.longitude_deg, arp.latitude_deg) if projection else None},
            'runways': [item for layer in layers for item in layer['outlines']],
            'leg_tracks': [], 'nominal_tracks': [], 'wind_spirals': [], 'vor_tolerances': []}


def apply_coordinates(project, chart, coordinates):
    if chart_constructions(project, chart):
        raise TableError('本图已有工具成果，尚未接入按航图坐标重建；不能更换绘图坐标')
    candidate = chart.model_copy(update={'coordinates': coordinates})
    result = chart_scene(project, candidate)
    chart.coordinates = coordinates
    for view_id in [chart.id, *[p.id for p in project.procedures if p.chart_id == chart.id]]:
        if view_id in project.map_views:
            project.map_views[view_id].camera = None
    return result
