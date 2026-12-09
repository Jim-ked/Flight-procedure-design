<script setup>
import { computed, nextTick, onMounted, onUnmounted, reactive, ref, watch } from 'vue'
import { Splitpanes, Pane } from 'splitpanes'
import 'splitpanes/dist/splitpanes.css'
import './attributeWorkspace.css'
import { request } from './api'
import { datasetNames, pathName } from './display'
import { workspaceLayers, initializeLayers } from './workspaceLayers'
import UiIcon from './components/UiIcon.vue'
import WorkspaceToolbar from './components/WorkspaceToolbar.vue'
import WorkspaceLayout from './components/WorkspaceLayout.vue'
import ProjectContents from './components/ProjectContents.vue'
import LayerContents from './components/LayerContents.vue'
import ToolCatalog from './components/ToolCatalog.vue'
import DatasetView from './components/DatasetView.vue'
import ChartPoints from './components/ChartPoints.vue'
import ProcedurePoints from './components/ProcedurePoints.vue'
import PointUseProperties from './components/PointUseProperties.vue'
import PathEditor from './components/PathEditor.vue'
import LegTable from './components/LegTable.vue'
import DesignMap from './components/DesignMap.vue'
import DepartureTP from './components/DepartureTP.vue'
import TurnPerformance from './components/TurnPerformance.vue'
import NominalTurn from './components/NominalTurn.vue'
import SingleWindSpiral from './components/SingleWindSpiral.vue'
import ProjectFiles from './components/ProjectFiles.vue'

const project = ref(null), scene = ref(null)
const projectFiles = ref(null)
const legEditor = ref(null), legPicking = ref(false), legDraft = ref(false)
const toolGroups = ref([])
const busy = ref(false), dirty = ref(false), error = ref(''), savedState = ref('正在载入…')
const activeId = ref('project'), openViews = ref(['project'])
const viewTabs = ref(null)
const leftOpen = ref(true), contentTab = ref('data'), rightOpen = ref(true)
const tableOpen = ref(true), tableMaximized = ref(false), mapPanel = ref(null)
const activeArea = ref('map'), pointTable = ref(null), pointSelections = reactive({})
const rightMode = ref('tools'), propertiesOwner = ref(null), propertiesDirty = ref(false)
const panel = ref('catalog'), windAction = ref('spiral')
const tpPreview = ref(null)
const tpEdit = ref(null)
const chartRows = ref([])
const currentChartId = computed(() => project.value?.charts.find(c => c.id === activeId.value)?.id || procedureId.value && procedure(procedureId.value).chart_id || null)
async function refreshChartPoints() {
  markDirty()
  const id = currentChartId.value
  try {
    const [rows, data] = await Promise.all([request(`/charts/${id}/points`), request('/project')])
    project.value.charts = data.charts
    if (currentChartId.value === id) {
      chartRows.value = rows
      if (tpEdit.value && !rows.some(r => r.point.id === tpEdit.value.pointId)) { panel.value = 'catalog'; tpEdit.value = null }
    }
  } catch (failure) { error.value = failure.message }
}
async function adoptTP(inputs, pointId) {
  const id = currentChartId.value
  const state = await request(`/charts/${id}/departure-tps` + (pointId ? `/${pointId}` : ''), pointId ? 'PUT' : 'POST', inputs)
  markDirty()
  project.value.charts = (await request('/project')).charts
  if (currentChartId.value === id) {
    chartRows.value = await request(`/charts/${id}/points`)
    openChartPoints()
    const chart = project.value.charts.find(c => c.id === id)
    tpEdit.value = { pointId: state.point.id, result: chart.departure_tps.find(tp => tp.id === state.point.position_ref.object_id) }
  }
  return state
}
function editTP(pointId) {
  const chart = project.value.charts.find(c => c.id === currentChartId.value)
  const point = chart.points.find(p => p.id === pointId)
  tpEdit.value = { pointId, result: chart.departure_tps.find(tp => tp.id === point.position_ref.object_id) }
  cancelPick(); panel.value = 'departure-tp'; rightMode.value = 'tools'; rightOpen.value = true
}
function openChartPoints() {
  openTable({ id: 'chart-points', kind: 'chart-points', name: '本图用点' })
}
const visibleTP = computed(() => rightOpen.value && rightMode.value === 'tools' && panel.value === 'departure-tp' ? tpPreview.value : null)
const turnEditor = ref(null), spiralEditor = ref(null)
const drafts = reactive({ nominal: false, spiral: false })
const tasks = reactive({ nominal: { id: 'new:project', procedureId: null }, spiral: { id: 'new:project', procedureId: null } })
const tables = ref([{ id: 'data:fixes', kind: 'dataset', dataset: 'fixes', name: '定位点' }])
const activeTable = ref('data:fixes'), selections = reactive({})
const mapSelection = ref(null), focusRequest = ref(null)
const table = computed(() => tables.value.find(item => item.id === activeTable.value))
const pointTableActive = computed(() => tableOpen.value && table.value?.kind === 'points' && activeArea.value === 'table')
const selectedPoints = computed(() => table.value?.kind === 'points' ? pointSelections[table.value.procedureId] ?? [] : [])
const tableSize = computed(() => ['points', 'legs', 'chart-points'].includes(table.value?.kind) ? 60 : 32)
const procedureId = computed(() => project.value?.procedures.some(item => item.id === activeId.value) ? activeId.value : null)
const procedure = id => project.value.procedures.find(item => item.id === id)
watch(currentChartId, async id => {
  tpEdit.value = null
  chartRows.value = []
  if (!id) return
  try { const rows = await request(`/charts/${id}/points`); if (currentChartId.value === id) chartRows.value = rows }
  catch (failure) { error.value = failure.message }
})
const viewName = id => id === 'project' ? '工程总览' : (project.value.charts.find(item => item.id === id) ?? procedure(id)).name
const layers = computed(() => {
  if (!project.value || !scene.value) return []
  const items = workspaceLayers(project.value, scene.value, activeId.value === 'project' ? null : activeId.value).filter(l => l.dataset !== 'procedure_points')
  if (currentChartId.value) items.unshift({ id: 'chart_points', dataset: 'chart_points', name: '本图用点', group: '航图绘图', chartId: currentChartId.value, visible: true, color: '#146bc2', items: chartRows.value.map(r => ({ ...r.point, label: r.label, xy: r.xy, reference: r.point.position_ref })) })
  return items
})
const settings = computed(() => project.value?.map_views[activeId.value])
const activeEditor = computed(() => windAction.value === 'nominal' ? turnEditor.value : spiralEditor.value)
const editor = computed(() => rightOpen.value && rightMode.value === 'tools' && panel.value === 'wind' ? activeEditor.value : null)
const windParameter = ref(null)
const toolParameters = computed(() => {
  const inputs = activeEditor.value?.inputs
  return { ias_kt: inputs?.ias_kt ?? null, altitude_m: inputs?.altitude_m ?? null,
    isa_deviation_c: inputs?.isa_deviation_c ?? null, bank_deg: inputs?.bank_deg ?? null,
    wind_kt: windAction.value === 'spiral' ? inputs?.wind_kt ?? null : windParameter.value }
})
function editParameter(key, value) {
  if (key === 'wind_kt') windParameter.value = value
  activeEditor.value.setParameters({ [key]: value })
}
const picking = computed(() => legPicking.value || Boolean(editor.value?.picking))
const taskOwner = computed(() => {
  const id = tasks[windAction.value]?.procedureId
  return id ? procedure(id).name : '工程构造'
})
const unapplied = computed(() => drafts.nominal || drafts.spiral || propertiesDirty.value || legDraft.value)
const status = computed(() => (dirty.value ? '未保存' : savedState.value) + (unapplied.value ? ' · 参数未应用' : ''))
const methods = {
  nominal: { collection: 'nominal_turns', geometry: 'nominal_tracks', response: 'map_track' },
  spiral: { collection: 'wind_spirals', geometry: 'wind_spirals', response: 'map_spiral' },
}
watch(layers, value => { if (settings.value) initializeLayers(settings.value, value) }, { flush: 'sync' })
watch(activeId, async () => {
  await nextTick()
  viewTabs.value?.querySelector('[aria-current="page"]')?.scrollIntoView({ block: 'nearest', inline: 'nearest' })
})
function markDirty() { dirty.value = true }
function prepareView(id) { project.value.map_views[id] ??= { layers: {}, camera: null } }
function rememberCamera() { if (mapPanel.value) settings.value.camera = mapPanel.value.getCamera() }
function cancelPick() { legEditor.value?.finish(); turnEditor.value?.cancelPick(); spiralEditor.value?.cancelPick() }

function pickLeg(value) {
  legPicking.value = value
  if (!value) return
  turnEditor.value?.cancelPick(); spiralEditor.value?.cancelPick()
  for (const layer of layers.value) {
    if (['fixes', 'navaids'].includes(layer.dataset) && !settings.value.layers[layer.id].visible) {
      settings.value.layers[layer.id].visible = true
      markDirty()
    }
  }
}
async function load() {
  busy.value = true
  try {
    const [data, location, tools] = await Promise.all([request('/project'), request('/project/location'), request('/tools')])
    toolGroups.value = tools
    const saved = await projectFiles.value.initialize(data, location.path)
    if (!data) { savedState.value = '未打开项目'; return }
    await activateProject({ project: data, scene: await request('/map'), unsaved: !saved })
  } catch (failure) { error.value = failure.message; savedState.value = '载入失败' }
  finally { busy.value = false }
}
async function activateProject({ project: data, scene: geometry, unsaved = false }) {
  cancelPick()
  scene.value = null
  await nextTick()
  activeId.value = 'project'; openViews.value = ['project']
  activeTable.value = 'data:fixes'
  tables.value = [{ id: 'data:fixes', kind: 'dataset', dataset: 'fixes', name: '定位点' }]
  for (const state of [selections, pointSelections]) for (const key of Object.keys(state)) delete state[key]
  mapSelection.value = null; focusRequest.value = null; tpPreview.value = null
  propertiesOwner.value = null; propertiesDirty.value = false
  rightMode.value = 'tools'; panel.value = 'catalog'; windAction.value = 'spiral'; windParameter.value = null
  for (const kind of Object.keys(tasks)) { tasks[kind] = { id: 'new:project', procedureId: null }; drafts[kind] = false }
  legPicking.value = false; legDraft.value = false
  contentTab.value = 'data'; activeArea.value = 'map'; tableOpen.value = true; tableMaximized.value = false
  data.map_views.project ??= { layers: {}, camera: null }
  project.value = data
  scene.value = geometry
  error.value = ''; dirty.value = unsaved; savedState.value = unsaved ? '未保存' : '已载入'
}
function openView(id) {
  if (activeId.value === id) return
  rememberCamera()
  cancelPick()
  prepareView(id)
  openViews.value = [id]
  activeId.value = id
  mapSelection.value = null
}
function closeView(id) {
  if (id === 'project') return
  if (activeId.value === id) openView('project')
  openViews.value = openViews.value.filter(value => value !== id)
}
function openTable(item) {
  if (!tables.value.some(value => value.id === item.id)) tables.value.push(item)
  activeTable.value = item.id
  tableOpen.value = true
  tableMaximized.value = false
  activeArea.value = 'table'
}
function openDataset(dataset, owner = procedureId.value, chartId = null) {
  if (dataset === 'leg_tracks') return openLegs(owner ? procedure(owner).chart_id : chartId ?? activeId.value, owner)
  if (dataset === 'chart_points') return openChartPoints()
  if (dataset === 'procedure_points') {
    if (!owner) return
    openView(owner)
    openTable({ id: 'points:' + owner, kind: 'points', procedureId: owner, name: procedure(owner).name + ' · 用点' })
  } else if (datasetNames[dataset]) openTable({ id: 'data:' + dataset, kind: 'dataset', dataset, name: datasetNames[dataset] })
}
function selectCatalog(id) {
  const owner = procedure(id)
  const chart = project.value.charts.find(c => c.id === id)
  if (chart || owner?.chart_id) openLegs(chart?.id ?? owner.chart_id, owner?.id)
  else openView(id)
}
function openLegs(chartId, owner = null) {
  const target = owner ? procedure(owner) : project.value.charts.find(c => c.id === chartId)
  openView(target.id)
  const entry = { id: 'legs', kind: 'legs', chartId, procedureId: owner, name: target.name + ' · 航迹构造' }
  const previous = tables.value.find(item => item.id === 'legs')
  if (previous) Object.assign(previous, entry)
  openTable(entry)
}
function applyLeg({ action, chartId, procedureId: owner, id, legId, state }) {
  const chart = project.value.charts.find(c => c.id === chartId)
  const target = owner ? procedure(owner) : null
  if (['add', 'define', 'independent'].includes(action)) {
    const index = chart.legs.findIndex(l => l.id === state.leg.id)
    if (index < 0) chart.legs.push(state.leg)
    else chart.legs[index] = state.leg
    scene.value.leg_tracks = scene.value.leg_tracks.filter(t => !(t.chart_id === chartId && t.id === state.leg.id))
    if (state.geometry) scene.value.leg_tracks.push(state.geometry)
    if (action === 'add' && state.use) target.leg_uses.push(state.use)
    if (action === 'independent') target.leg_uses.find(u => u.id === id).leg_id = state.leg.id
  } else if (action === 'reference') target.leg_uses.push(state)
  else if (action === 'order') target.leg_uses = state
  else if (action === 'detach') target.leg_uses = target.leg_uses.filter(u => u.id !== id)
  else {
    chart.legs = chart.legs.filter(l => l.id !== legId)
    scene.value.leg_tracks = scene.value.leg_tracks.filter(t => !(t.chart_id === chartId && t.id === legId))
  }
  mapSelection.value = null
  markDirty()
}
function openPath(owner, pathId) {
  openView(owner)
  openTable({ id: 'path:' + pathId, kind: 'path', procedureId: owner, pathId,
    name: pathName(procedure(owner).paths.find(item => item.id === pathId)) })
}
function closeTable(id) {
  const index = tables.value.findIndex(item => item.id === id)
  tables.value.splice(index, 1)
  if (activeTable.value === id) activeTable.value = tables.value[Math.min(index, tables.value.length - 1)]?.id
  if (!tables.value.length) tableOpen.value = false
}
function selectRecord(dataset, id, owner = procedureId.value) {
  let reference
  if (dataset === 'chart_points') return openChartPoints()
  if (dataset === 'procedure_points') {
    reference = procedure(owner).point_uses.find(item => item.id === id).position_ref
    pointSelections[owner] = [id]
    propertiesOwner.value = owner
  }
  const selection = { dataset, id, reference, ...(dataset === 'procedure_points' ? { procedureId: owner } : {}) }
  if (dataset !== 'procedure_points') selections['data:' + dataset] = id
  if (editor.value?.selectOnMap(selection)) { mapSelection.value = selection; return }
  if (dataset === 'procedure_points') openView(owner)
  mapSelection.value = selection
}
function selectPoints(ids, owner) {
  pointSelections[owner] = ids
  propertiesOwner.value = owner
  if (ids.length === 1) { selectRecord('procedure_points', ids[0], owner); return }
  openView(owner)
  mapSelection.value = ids.length ? { dataset: 'procedure_points', ids } : null
}
function showPointProperties() { propertiesOwner.value = table.value.procedureId; rightMode.value = 'properties'; rightOpen.value = true; cancelPick() }
function locatePoints() { locate({ dataset: 'procedure_points', ids: selectedPoints.value }, table.value.procedureId) }
function selectOnMap(selection) {
  if (busy.value) return
  if (selection.dataset === 'chart_points') { mapSelection.value = selection; openChartPoints(); return }
  if (legPicking.value) { legEditor.value.selectOnMap(selection); return }
  if (picking.value) { selectRecord(selection.dataset, selection.id); return }
  const kind = Object.keys(methods).find(key => methods[key].collection === selection.dataset)
  if (kind) { openObject(kind, selection.id); return }
  const owner = selection.procedureId ?? procedureId.value
  selectRecord(selection.dataset, selection.id, owner)
  if (selection.dataset !== 'airport') openDataset(selection.dataset, owner, selection.chartId)
  activeArea.value = 'map'
}
async function locate(selection = mapSelection.value, owner = procedureId.value) {
  if (!selection) return
  if (selection.dataset === 'procedure_points') openView(owner)
  tableMaximized.value = false
  for (const layer of layers.value) {
    if (layer.dataset === selection.dataset && layer.items.some(item => selection.ids ? selection.ids.includes(item.id) : item.id === selection.id) && !settings.value.layers[layer.id].visible) {
      settings.value.layers[layer.id].visible = true
      markDirty()
    }
  }
  await nextTick()
  focusRequest.value = { ...selection }
}
async function newDesign(kind = windAction.value) {
  const parameters = { ...toolParameters.value }
  windParameter.value = parameters.wind_kt
  cancelPick()
  windAction.value = kind
  tasks[kind] = { id: 'new:' + activeId.value, procedureId: procedureId.value }
  panel.value = 'wind'
  rightMode.value = 'tools'
  rightOpen.value = true
  await nextTick()
  activeEditor.value.setParameters(parameters)
}
function switchAction(kind) { if (kind !== windAction.value) newDesign(kind) }
async function locateTP() {
  tableMaximized.value = false
  await nextTick()
  mapPanel.value.fitPreview()
}
function openTool(id = 'wind_spiral') {
  if (id === 'key_positions') { tpEdit.value = null; cancelPick(); panel.value = 'departure-tp'; rightMode.value = 'tools'; rightOpen.value = true; return }
  rightMode.value = 'tools'; rightOpen.value = true
  if (tasks[windAction.value].id.startsWith('new:') && !drafts[windAction.value]) newDesign()
  else panel.value = 'wind'
}
function openObject(kind, id) {
  const object = project.value[methods[kind].collection].find(item => item.id === id)
  openView(object.procedure_id ?? 'project')
  cancelPick()
  tasks[kind] = { id, procedureId: object.procedure_id }
  panel.value = 'wind'; windAction.value = kind; rightOpen.value = true; rightMode.value = 'tools'
  mapSelection.value = { dataset: methods[kind].collection, id }
}
function applyDesign(kind, state) {
  const method = methods[kind]
  const records = project.value[method.collection]
  const index = records.findIndex(item => item.id === state.object.id)
  if (index < 0) records.push(state.object)
  else records[index] = state.object
  scene.value[method.geometry] = [...scene.value[method.geometry].filter(item => item.id !== state.object.id), state[method.response]]
  if (kind === 'nominal') Object.assign(scene.value.procedure_points, state.procedure_points)
  markDirty()
  openObject(kind, state.object.id)
}
function removeDesign(kind, id) {
  const method = methods[kind]
  project.value[method.collection] = project.value[method.collection].filter(item => item.id !== id)
  scene.value[method.geometry] = scene.value[method.geometry].filter(item => item.id !== id)
  mapSelection.value = null
  newDesign(kind)
  markDirty()
}
function applyPath(owner, state) {
  const target = procedure(owner)
  target.paths[target.paths.findIndex(item => item.id === state.path.id)] = state.path
  for (const use of state.point_uses) {
    const index = target.point_uses.findIndex(item => item.id === use.id)
    if (index < 0) target.point_uses.push(use)
    else target.point_uses[index] = use
  }
  scene.value.procedure_points[owner] = state.map_points
  markDirty()
}
function applyPointUse(owner, state) {
  const uses = procedure(owner).point_uses
  uses[uses.findIndex(use => use.id === state.point_use.id)] = state.point_use
  scene.value.procedure_points[owner] = state.map_points
  markDirty()
}
function removePointUse(owner, id) {
  procedure(owner).point_uses = procedure(owner).point_uses.filter(use => use.id !== id)
  scene.value.procedure_points[owner] = scene.value.procedure_points[owner].filter(point => point.id !== id)
  pointSelections[owner] = (pointSelections[owner] ?? []).filter(selected => selected !== id)
  mapSelection.value = null
  markDirty()
}
function applyCatalog({ action, target, result }) {
  cancelPick()
  if (action === 'addChart') {
    project.value.charts.push(result)
    contentTab.value = 'procedure'
    selectCatalog(result.id)
  } else if (action === 'addProcedure') {
    scene.value.procedure_points[result.id] = []
    project.value.procedures.push(result)
    openLegs(result.chart_id, result.id)
  } else if (action === 'rename' || action === 'move') {
    if (target.kind === 'project') project.value.name = result.name
    else {
      const records = target.kind === 'chart' ? project.value.charts : project.value.procedures
      records[records.findIndex(item => item.id === target.id)] = result
      for (const item of tables.value) {
        if (item.kind === 'points' && item.procedureId === target.id) item.name = result.name + ' · 用点'
        if (item.kind === 'legs' && (item.procedureId || item.chartId) === target.id) { item.name = result.name + ' · 航段'; if (action === 'move') item.chartId = result.chart_id }
      }
    }
  } else if (action === 'remove') {
    const owners = project.value.procedures.filter(p => target.kind === 'chart' ? p.chart_id === target.id : p.id === target.id).map(p => p.id)
    const removed = new Set([target.id, ...owners])
    if (removed.has(activeId.value)) openView('project')
    openViews.value = openViews.value.filter(id => !removed.has(id))
    for (const item of [...tables.value]) if (removed.has(item.procedureId) || removed.has(item.chartId)) closeTable(item.id)
    if (removed.has(propertiesOwner.value)) { propertiesOwner.value = null; propertiesDirty.value = false; rightMode.value = 'tools' }
    for (const kind of Object.keys(methods)) {
      if (removed.has(tasks[kind].procedureId)) { tasks[kind] = { id: 'new:project', procedureId: null }; drafts[kind] = false }
      const method = methods[kind]
      project.value[method.collection] = project.value[method.collection].filter(item => !removed.has(item.procedure_id))
      const ids = new Set(project.value[method.collection].map(item => item.id))
      scene.value[method.geometry] = scene.value[method.geometry].filter(item => ids.has(item.id))
    }
    project.value.procedures = project.value.procedures.filter(p => !removed.has(p.id))
    project.value.charts = project.value.charts.filter(c => !removed.has(c.id))
    scene.value.leg_tracks = scene.value.leg_tracks.filter(t => !removed.has(t.chart_id))
    for (const id of removed) { delete project.value.map_views[id]; delete scene.value.procedure_points[id]; delete pointSelections[id] }
    mapSelection.value = null
  }
  markDirty()
}
async function saveViews() {
  rememberCamera()
  await request('/project/map-views', 'PUT', project.value.map_views)
}
function save() { return projectFiles.value.save() }
function command(id) {
  if (id === 'contents') leftOpen.value = !leftOpen.value
  else if (id === 'right') { rightOpen.value = !(rightOpen.value && rightMode.value === 'tools'); rightMode.value = 'tools'; cancelPick() }
  else if (id === 'open-wind') openTool()
  else if (id === 'table') { if (!table.value) openDataset(procedureId.value ? 'procedure_points' : 'fixes'); else tableOpen.value = !tableOpen.value }
  else if (id === 'clear') { mapSelection.value = null; for (const key of Object.keys(selections)) selections[key] = null; for (const key of Object.keys(pointSelections)) pointSelections[key] = [] }
  else if (id === 'locate') locate()
  else if (id === 'fit') { tableMaximized.value = false; nextTick(() => mapPanel.value.fitAll()) }
  else if (id === 'airport') { tableMaximized.value = false; nextTick(() => mapPanel.value.fitAirport()) }
}
async function locateLayer(id) {
  tableMaximized.value = false
  if (!settings.value.layers[id].visible) { settings.value.layers[id].visible = true; markDirty() }
  await nextTick()
  mapPanel.value.fitLayer(id)
}
function keyboard(event) {
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 's') { event.preventDefault(); save() }
  if (event.key === 'Escape') cancelPick()
}
function beforeUnload(event) { if (dirty.value || unapplied.value) { event.preventDefault(); event.returnValue = '' } }
onMounted(() => { load(); window.addEventListener('keydown', keyboard); window.addEventListener('beforeunload', beforeUnload) })
onUnmounted(() => { window.removeEventListener('keydown', keyboard); window.removeEventListener('beforeunload', beforeUnload) })
</script>

<template>
  <div class="app-shell">
    <header class="titlebar">
      <ProjectFiles ref="projectFiles" :project="project" :dirty="dirty" :unapplied="unapplied" :busy="busy" :save-views="saveViews"
        @busy="busy = $event" @activated="activateProject" @saved="dirty = false; savedState = '已保存'; error = ''" @error="error = $event" />
      <UiIcon name="curve" /><strong>飞行程序设计</strong><span v-if="project" class="project-title" :title="project.name">— {{ project.name }}</span>
      <button title="保存工程 (Ctrl+S)" aria-label="保存工程" :disabled="!project || busy" @click="save"><UiIcon name="save" /></button>
      <span class="save-status" role="status">{{ status }}</span>
    </header>
    <WorkspaceToolbar v-if="project" :has-selection="!!mapSelection"
      :left-open="leftOpen" :right-open="rightOpen && rightMode === 'tools'" :table-open="tableOpen" :table-active="pointTableActive" :selected-count="selectedPoints.length"
      @command="command" @table-command="pointTable.command($event)" />
    <div v-if="error" class="app-error" role="alert">{{ error }}<button aria-label="关闭错误提示" @click="error = ''">×</button></div>
    <main v-if="!project && !busy" class="empty-project">
      <h1>尚未打开项目</h1><div><button @click="projectFiles.newProject()">新建项目</button><button @click="projectFiles.openProject()">打开项目</button></div>
    </main>
    <WorkspaceLayout v-if="project && scene" :left-open="leftOpen" :right-open="rightOpen">
      <template #contents>
        <aside class="contents-pane" aria-label="内容窗格">
          <header class="pane-heading"><strong>内容</strong><button aria-label="收起内容" @click="leftOpen = false"><UiIcon name="close" /></button></header>
          <nav class="content-tabs" aria-label="内容分类">
            <button v-for="(name, key) in { data: '数据', procedure: '程序', layers: '图层' }" :key="key" :aria-pressed="contentTab === key" @click="contentTab = key">{{ name }}</button>
          </nav>
          <ProjectContents v-show="contentTab !== 'layers'" :project="project" :active-id="activeId" :section="contentTab" :selection="mapSelection" :busy="busy"
            @chart-points="openChartPoints" @dataset="openDataset" @view="selectCatalog" @path="openPath" @object="openObject" @catalog-updated="applyCatalog" @busy="busy = $event" />
          <template v-if="contentTab === 'layers'">
            <div class="layer-view-name">{{ viewName(activeId) }}</div>
            <LayerContents :key="activeId" :layers="layers" :settings="settings" :selection="mapSelection"
              @changed="markDirty" @table="openDataset" @locate="locateLayer" />
          </template>
        </aside>
      </template>
        <main class="document-area">
          <nav ref="viewTabs" class="document-tabs" aria-label="图面标签">
            <div v-for="id in openViews" :key="id" class="document-tab" :class="{ active: activeId === id }">
              <button :aria-current="activeId === id ? 'page' : undefined" @click="openView(id)">{{ viewName(id) }}</button>
              <button v-if="id !== 'project'" :aria-label="'关闭图面 ' + viewName(id)" @click="closeView(id)">×</button>
            </div>
          </nav>
          <Splitpanes horizontal class="map-table-panes" :maximize-panes="false">
            <Pane :size="tableMaximized ? 0 : tableOpen ? 100 - tableSize : 100" :min-size="tableMaximized ? 0 : 20">
              <DesignMap ref="mapPanel" :scene="scene" :layers="layers" :settings="settings" :view-id="activeId"
                :preview="visibleTP" :picking="picking" :selection="mapSelection" :focus-request="focusRequest" @select="selectOnMap" @pointerdown="activeArea = 'map'" />
            </Pane>
            <Pane v-if="tableOpen && table" :size="tableMaximized ? 100 : tableSize" :min-size="20">
              <section class="table-pane" @focusin="activeArea = 'table'" @pointerdown="activeArea = 'table'">
                <nav class="document-tabs table-tabs" aria-label="表格标签">
                  <div v-for="item in tables" :key="item.id" class="document-tab" :class="{ active: activeTable === item.id }">
                    <button :aria-current="activeTable === item.id ? 'page' : undefined" @click="activeTable = item.id">{{ item.name }}</button>
                    <button :aria-label="'关闭表格 ' + item.name" @click="closeTable(item.id)">×</button>
                  </div>
                  <button class="table-maximize" :aria-label="tableMaximized ? '还原表格' : '最大化表格'" @click="tableMaximized = !tableMaximized"><UiIcon name="expand" /></button>
                </nav>
                <KeepAlive>
                  <DatasetView v-if="table.kind === 'dataset'" :key="table.id" :kind="table.dataset" :records="project.datasets[table.dataset]" :selected="selections[table.id]"
                    @select="selectRecord(table.dataset, $event)" @locate="locate({ dataset: table.dataset, id: $event })" />
                  <ChartPoints v-else-if="table.kind === 'chart-points' && currentChartId" :key="currentChartId" :project="project" :chart-id="currentChartId" :rows="chartRows" :busy="busy" @busy="busy = $event" @updated="refreshChartPoints" @edit-tp="editTP" @select="mapSelection = { dataset: 'chart_points', ids: $event }" @locate="locate({ dataset: 'chart_points', ids: $event })" />
                  <ProcedurePoints v-else-if="table.kind === 'points'" ref="pointTable" :key="table.id" :project="project" :procedure="procedure(table.procedureId)" :selected="selectedPoints" :picking="picking"
                    @select="selectPoints($event, table.procedureId)" @locate="locatePoints" @properties="showPointProperties" />
                  <LegTable ref="legEditor" v-else-if="table.kind === 'legs'" :key="'legs:' + (table.procedureId || table.chartId)" :project="project" :scene="scene" :chart-id="table.chartId" :procedure-id="table.procedureId" :selection="mapSelection" :busy="busy"
                    @new-turn="openView(table.procedureId); newDesign('nominal')" @edit-turn="openObject('nominal', $event)"
                    @select-turn="openView(table.procedureId || table.chartId); mapSelection = { dataset: 'nominal_turns', id: $event }"
                    @locate-turn="locate({ dataset: 'nominal_turns', id: $event })"
                    @updated="applyLeg" @busy="busy = $event" @picking="pickLeg" @draft-change="legDraft = $event" @select="openView(table.procedureId || table.chartId); mapSelection = { dataset: 'leg_tracks', id: $event }"
                    @locate="openView(table.procedureId || table.chartId); locate({ dataset: 'leg_tracks', id: $event })" />
                  <PathEditor v-else-if="table.kind === 'path'" :key="table.id" :project="project" :procedure="procedure(table.procedureId)" :path="procedure(table.procedureId).paths.find(item => item.id === table.pathId)"
                    :busy="busy" @updated="applyPath" @busy="busy = $event" @select="selectRecord('procedure_points', $event, table.procedureId)"
                    @point-use="selectRecord('procedure_points', $event, table.procedureId); openDataset('procedure_points', table.procedureId)" />
                </KeepAlive>
              </section>
            </Pane>
          </Splitpanes>
        </main>
      <template #tools>
        <aside class="task-pane">
          <header class="pane-heading"><strong>{{ rightMode === 'properties' ? '属性' : panel === 'catalog' ? '工具箱' : panel === 'departure-tp' ? '关键位置计算' : '风螺旋' }}</strong>
            <button aria-label="收起工具窗格" @click="rightOpen = false; cancelPick()"><UiIcon name="close" /></button></header>
          <PointUseProperties v-if="propertiesOwner" v-show="rightMode === 'properties'" :project="project" :procedure="procedure(propertiesOwner)"
            :selected="pointSelections[propertiesOwner] ?? []" :busy="busy" @updated="applyPointUse" @removed="removePointUse"
            @source="openObject('nominal', $event)" @busy="busy = $event" @draft-change="propertiesDirty = $event" />
          <ToolCatalog v-show="rightMode === 'tools' && panel === 'catalog'" :groups="toolGroups" @open="openTool" />
          <DepartureTP v-if="panel === 'departure-tp'" v-show="rightMode === 'tools'" :key="activeId + (tpEdit?.pointId || 'new')" :editing="tpEdit" :project="project" :chart-id="currentChartId" :adopt="adoptTP" :busy="busy"
            @busy="busy = $event" @preview="tpPreview = $event" @locate="locateTP" @back="panel = 'catalog'" />
          <section v-show="rightMode === 'tools' && panel === 'wind'" class="wind-workspace" aria-label="风螺旋工具">
            <div class="task-context"><button aria-label="返回工具目录" @click="panel = 'catalog'; cancelPick()"><UiIcon name="back" /></button><span>{{ taskOwner }}</span>
              <button :disabled="busy" @click="newDesign(windAction)">新建</button></div>
            <div class="wind-body">
              <TurnPerformance :inputs="toolParameters" :drawing-busy="busy" @edit="editParameter" />
              <label class="drawing-action">绘制内容<select :value="windAction" :disabled="busy" @change="switchAction($event.target.value)"><option value="nominal">标称航迹</option><option value="spiral">风螺旋</option></select></label>
            <NominalTurn v-show="windAction === 'nominal'" ref="turnEditor" :project="project" :object-id="tasks.nominal.id" :procedure-id="tasks.nominal.procedureId" :busy="busy"
              @busy="busy = $event" @applied="applyDesign('nominal', $event)" @removed="removeDesign('nominal', $event)" @draft-change="drafts.nominal = $event" />
            <SingleWindSpiral v-show="windAction === 'spiral'" ref="spiralEditor" :project="project" :object-id="tasks.spiral.id" :procedure-id="tasks.spiral.procedureId" :busy="busy"
              @busy="busy = $event" @applied="applyDesign('spiral', $event)" @removed="removeDesign('spiral', $event)" @draft-change="drafts.spiral = $event" />
            </div>
            <footer class="nominal-actions">
              <button v-if="activeEditor?.object" class="danger-text" :disabled="busy" @click="activeEditor.remove()">删除</button>
              <button :disabled="busy || !activeEditor?.changed" @click="activeEditor.reset()">还原</button>
              <button class="primary" :disabled="busy || (activeEditor?.object && !activeEditor.changed)" @click="activeEditor.submit()">{{ busy ? '处理中…' : activeEditor?.object ? '更新' : '生成' }}</button>
            </footer>
          </section>
          <nav class="dock-tabs" aria-label="右侧窗格">
            <button :aria-pressed="rightMode === 'tools'" @click="rightMode = 'tools'">工具</button>
            <button :aria-pressed="rightMode === 'properties'" :disabled="!propertiesOwner" @click="rightMode = 'properties'; cancelPick()">属性</button>
          </nav>
        </aside>
      </template>
    </WorkspaceLayout>
    <footer class="app-status"><span>{{ project?.airport.icao }}</span><span>{{ project ? viewName(activeId) : '项目' }}</span><span class="toolbar-end">米</span></footer>
  </div>
</template>
