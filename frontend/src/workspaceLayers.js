import { positionLabel } from './display'

export function workspaceLayers(project, scene, procedureId) {
  const layers = []
  function add(id, name, group, dataset, items, color, visible = true, kind = null) {
    layers.push({ id, name, group, dataset, items, color, visible, kind })
  }
  function results(owner, group, prefix = '', visible = true) {
    const turns = new Set(project.nominal_turns.filter(item => item.procedure_id === owner).map(item => item.id))
    const spirals = new Set(project.wind_spirals.filter(item => item.procedure_id === owner).map(item => item.id))
    if (turns.size) add(prefix + 'nominal_turns', '局部标称航迹', group, 'nominal_turns', scene.nominal_tracks.filter(item => turns.has(item.id)), '#007acc', visible, 'nominal')
    if (spirals.size) add(prefix + 'wind_spirals', '风螺旋构造', group, 'wind_spirals', scene.wind_spirals.filter(item => spirals.has(item.id)), '#8861b7', visible, 'spiral')
  }
  if (procedureId) {
    add('procedure_points', '程序用点', '程序绘图', 'procedure_points',
      scene.procedure_points[procedureId].map(point => ({ ...point, label: positionLabel(project, point.reference) })), '#146bc2')
    results(procedureId, '程序绘图')
  }
  if (!procedureId) {
    results(null, '工程构造')
    for (const procedure of project.procedures) results(procedure.id, '程序结果 · ' + procedure.name, procedure.id + ':', false)
  }
  const group = procedureId ? '工程参考' : '基础数据'
  add('navaids', '导航台', group, 'navaids', scene.navaids, '#3655b6')
  add('fixes', '定位点', group, 'fixes', scene.fixes, '#2777a8', !procedureId)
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
