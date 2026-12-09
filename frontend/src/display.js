export const datasetNames = {
  obstacles: '障碍物', fixes: '定位点', runways: '跑道', navaids: '导航台',
}
export const roles = {
  waypoint: '航路点', IAF: 'IAF', IF: 'IF', FAF: 'FAF', MAPt: 'MAPt',
  missed_target: '复飞终点',
}
export const passingNames = { fly_by: '旁切', fly_over: '飞越' }
export const reportingNames = { compulsory: '强制报告', on_request: '按要求报告' }
export const runwayRoles = { threshold: '入口', der: 'DER', physical_end: '物理端' }

export function positionXY(project, scene, reference) {
  if (reference.kind === 'grid_point') return reference.xy
  if (reference.kind === 'airport') return scene.arp.xy
  if (reference.kind === 'chart_point') {
    const chart = project.charts.find(c => c.id === reference.chart_id)
    const point = chart.points.find(p => p.id === reference.point_id)
    if (point.position_ref.kind === 'departure_tp') return chart.departure_tps.find(tp => tp.id === point.position_ref.object_id).xy
    return positionXY(project, scene, point.position_ref)
  }
  if (reference.kind === 'runway') {
    const runway = project.datasets.runways.find(r => r.id === reference.id)
    const direction = runway.directions.find(d => d.id === reference.direction_id)
    const id = direction[{ der: 'departure_end_id', threshold: 'threshold_id', physical_end: 'physical_end_id' }[reference.role]]
    return scene.runways.find(r => r.id === runway.id).positions[id]
  }
  return scene[{ fix: 'fixes', navaid: 'navaids', obstacle: 'obstacles' }[reference.kind]].find(p => p.id === reference.id).xy
}

export function valueText(value) {
  return value == null || value === '' ? '—' : String(value)
}

export function altitudeText(altitude) {
  if (altitude === null) return '—'
  const prefix = { at: '= ', at_or_above: '≥ ', at_or_below: '≤ ', unknown: '' }
  const suffix = altitude.relation === 'unknown' ? '（关系未定）' : ''
  return `${prefix[altitude.relation]}${altitude.value_m}${suffix}`
}

export function positionLabel(project, reference) {
  switch (reference.kind) {
    case 'grid_point': return `E ${reference.xy[0].toFixed(2)} / N ${reference.xy[1].toFixed(2)} m`
    case 'chart_point': {
      const chart = project.charts.find(c => c.id === reference.chart_id)
      const point = chart.points.find(p => p.id === reference.point_id)
      if (point.position_ref.kind !== 'departure_tp') return positionLabel(project, point.position_ref)
      const tp = chart.departure_tps.find(t => t.id === point.position_ref.object_id)
      return `TP · ${positionLabel(project, tp.inputs.der)} · ${tp.inputs.turn_altitude_m} m`
    }
    case 'airport': return `${project.airport.icao} ARP`
    case 'fix': return project.datasets.fixes.find(row => row.id === reference.id).label
    case 'obstacle': return project.datasets.obstacles.find(row => row.id === reference.id).ident
    case 'navaid': {
      const row = project.datasets.navaids.find(row => row.id === reference.id)
      return `${row.ident ?? row.name} · ${row.facility_type}`
    }
    case 'runway': {
      const runway = project.datasets.runways.find(row => row.id === reference.id)
      const direction = runway.directions.find(row => row.id === reference.direction_id)
      return `${direction.designator} ${runwayRoles[reference.role]}`
    }
  }
}

export function legLabel(project, leg) {
  if (leg.name) return leg.name
  return leg.definition ? `${positionLabel(project, leg.definition.start)} → ${positionLabel(project, leg.definition.end)}` : '未定义航段'
}

export function vorLabel(project, object) {
  return `${positionLabel(project, object.inputs.station)} → ${positionLabel(project, object.inputs.target)}`
}
