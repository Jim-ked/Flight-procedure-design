
export function workspaceLayers(project, scene, viewId) {
  const layers = []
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
  } else if (!viewId) {
    for (const owner of project.charts) {
      const tracks = legTracks.filter(item => item.chart_id === owner.id)
      if (tracks.length) add(owner.id + ':leg_tracks', '航段大地线', owner.name, 'leg_tracks', tracks, '#007acc', false, null, owner.id)
    }
  }
  for (const procedure of procedures) {
    const prefix = chart ? procedure.id + ':' : ''
    const group = chart ? procedure.name : '程序绘图'
    results(procedure.id, group, prefix)
  }
  if (!viewId) {
    tolerances(null, '工程构造')
    for (const owner of project.charts) tolerances(owner.id, owner.name, owner.id + ':', false)
    results(null, '工程构造')
    for (const procedure of project.procedures) results(procedure.id, '程序结果 · ' + procedure.name, procedure.id + ':', false)
  }
  const group = viewId ? '工程参考' : '基础数据'
  add('navaids', '导航台', group, 'navaids', scene.navaids, '#3655b6')
  add('fixes', '定位点', group, 'fixes', scene.fixes, '#2777a8', !viewId)
  add('obstacles', '障碍物', group, 'obstacles', scene.obstacles, '#89867f')
  add('airport', 'ARP', group, 'airport', [scene.arp], '#8c6b8f')
  add('runways', '跑道', group, 'runways', scene.runways, '#555e68')
  return layers
}

export function initializeLayers(settings, layers) {
  for (const layer of layers) {
    if (!settings.layers[layer.id]) settings.layers[layer.id] = { visible: layer.visible, color: layer.color, labels: true }
  }
}
