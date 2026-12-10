
export function workspaceLayers(project, scene, viewId) {
  const layers = []
  if (!viewId) return layers
  const chart = project.charts.find(item => item.id === viewId)
  const procedures = chart ? project.procedures.filter(item => item.chart_id === chart.id) : project.procedures.filter(item => item.id === viewId)
  function add(id, name, group, dataset, items, color, visible = true, procedureId = null, chartId = null) {
    layers.push({ id, name, group, dataset, items, color, visible, procedureId, chartId })
  }
  function results(owner, group, prefix = '', visible = true) {
    const turns = new Set(project.nominal_turns.filter(item => item.procedure_id === owner).map(item => item.id))
    const spirals = new Set(project.wind_spirals.filter(item => item.procedure_id === owner).map(item => item.id))
    if (turns.size) add(prefix + 'nominal_turns', '局部标称航迹', group, 'nominal_turns', scene.nominal_tracks.filter(item => turns.has(item.id)), '#007acc', visible)
    if (spirals.size) add(prefix + 'wind_spirals', '风螺旋构造', group, 'wind_spirals', scene.wind_spirals.filter(item => spirals.has(item.id)), '#8861b7', visible)
  }
  function tolerances(chartId, group, prefix = '', visible = true) {
    const items = scene.vor_tolerances.filter(item => item.chart_id === chartId)
    if (items.length) add(prefix + 'vor_tolerances', 'VOR 角容差', group, 'vor_tolerances', items, '#ad6c16', visible, null, chartId)
  }
  const chartId = chart?.id || procedures[0]?.chart_id
  if (chartId) tolerances(chartId, '航图构造')
  const legTracks = scene.leg_tracks
  if (chart) {
    add('leg_tracks', '航段大地线', '航图绘图', 'leg_tracks', legTracks.filter(item => item.chart_id === chart.id), '#007acc', true, null, chart.id)
  } else if (procedures.length && procedures[0].chart_id) {
    const used = new Set(procedures[0].leg_uses.map(use => use.leg_id))
    add('leg_tracks', '航段大地线', '程序绘图', 'leg_tracks', legTracks.filter(item => item.chart_id === procedures[0].chart_id && used.has(item.id)), '#007acc', true, procedures[0].id, procedures[0].chart_id)
  }
  for (const procedure of procedures) {
    const prefix = chart ? procedure.id + ':' : ''
    const group = chart ? procedure.name : '程序绘图'
    results(procedure.id, group, prefix)
  }
  // Source tables do not become chart layers merely by being imported.
  // Chart reference layers are supplied by the chart workspace.
  return layers
}

export function initializeLayers(settings, layers) {
  for (const layer of layers) {
    if (!settings.layers[layer.id]) settings.layers[layer.id] = { visible: layer.visible, color: layer.color, labels: true }
  }
}
