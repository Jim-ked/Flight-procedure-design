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

export function valueText(value) {
  return value == null || value === '' ? '—' : String(value)
}

export function altitudeText(altitude) {
  if (altitude === null) return '—'
  const prefix = { at: '= ', at_or_above: '≥ ', at_or_below: '≤ ', unknown: '' }
  const suffix = altitude.relation === 'unknown' ? '（关系未定）' : ''
  return `${prefix[altitude.relation]}${altitude.value_m}${suffix}`
}

export function pathName(path) {
  return path.name.startsWith('via_') ? `经 ${path.name.slice(4)}` : path.name
}

export function positionLabel(project, reference) {
  switch (reference.kind) {
    case 'airport': return `${project.airport.icao} ARP`
    case 'fix': return project.datasets.fixes.find(row => row.id === reference.id).label
    case 'result': return `${project.nominal_turns.find(row => row.id === reference.object_id).inputs.name} · 转弯出口`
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

export function occurrenceRow(project, procedure, occurrence, index) {
  if (occurrence.anchor.kind === 'altitude_event') {
    return { id: occurrence.id, order: index + 1, name: '高度事件', role: '条件',
      altitude: `≥ ${occurrence.anchor.altitude_m}`, speed: '—', passing: '—', reporting: '—' }
  }
  const use = procedure.point_uses.find(item => item.id === occurrence.anchor.point_use_id)
  return {
    id: occurrence.id, order: index + 1, name: positionLabel(project, use.position_ref),
    role: roles[use.role] ?? use.role, altitude: altitudeText(use.constraints.altitude),
    speed: valueText(use.constraints.max_ias_kt), passing: passingNames[use.passing] ?? '—',
    reporting: reportingNames[use.reporting] ?? '—',
  }
}

export function legLabel(project, leg) {
  if (leg.name) return leg.name
  return leg.definition ? `${positionLabel(project, leg.definition.start)} → ${positionLabel(project, leg.definition.end)}` : '未定义航段'
}
