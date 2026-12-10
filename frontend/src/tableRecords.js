export const runwayPositionFields = ['runway', 'position_id', 'longitude_deg', 'latitude_deg', 'elevation_m', 'length_m', 'width_m']
export function tableRows(records, groupRunways = false) {
  if (!groupRunways) return records.map(row => ({ __record_id: row.id, __ids: [row.id], __point: row.point, __xy: row.xy, ...row.values }))
  const groups = new Map(), roles = { threshold: '入口', physical_end: '物理端', der: 'DER' }
  for (const row of records) {
    const key = JSON.stringify([row.values.runway, row.values.position_id])
    if (!groups.has(key)) groups.set(key, { __record_id: row.id, ...row.values, __xy: row.xy, __ids: [], __uses: [] })
    const group = groups.get(key); group.__ids.push(row.id); group.__uses.push(`${row.values.direction} ${roles[row.values.role]}`)
  }
  return [...groups.values()].map(row => ({ ...row, __uses: row.__uses.join(' / ') }))
}
