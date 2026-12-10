<script setup>
import { computed, nextTick, onMounted, onUnmounted, reactive, ref, watch } from 'vue'
import { Splitpanes, Pane } from 'splitpanes'
import 'splitpanes/dist/splitpanes.css'
import './attributeWorkspace.css'
import { request } from './api'
import { useDrawingPreview } from './useDrawingPreview'
import { datasetNames } from './display'
import { initializeLayers } from './workspaceLayers'
import UiIcon from './components/UiIcon.vue'
import WorkspaceToolbar from './components/WorkspaceToolbar.vue'
import WorkspaceLayout from './components/WorkspaceLayout.vue'
import ProjectContents from './components/ProjectContents.vue'
import LayerContents from './components/LayerContents.vue'
import ToolCatalog from './components/ToolCatalog.vue'
import DatasetView from './components/DatasetView.vue'
import DataImport from './components/DataImport.vue'
import ChartData from './components/ChartData.vue'
import PointSequence from './components/PointSequence.vue'
import ChartPoints from './components/ChartPoints.vue'
import LegTable from './components/LegTable.vue'
import DesignMap from './components/DesignMap.vue'
import DepartureTP from './components/DepartureTP.vue'
import ChartCoordinates from './components/ChartCoordinates.vue'
import NavaidTolerance from './components/NavaidTolerance.vue'
import TurnPerformance from './components/TurnPerformance.vue'
import NominalTurn from './components/NominalTurn.vue'
import SingleWindSpiral from './components/SingleWindSpiral.vue'
import ProjectFiles from './components/ProjectFiles.vue'

const project = ref(null), scene = ref(null)
const businessData = ref(null)
const drawingProject = computed(() => project.value && ({ ...project.value, datasets: businessData.value }))
const importTarget = ref(null), importSession = ref(0), dataDrafts = reactive({})
const projectFiles = ref(null)
const legEditor = ref(null), legPicking = ref(false), legDraft = ref(false)
const toolGroups = ref([])
const busy = ref(false), dirty = ref(false), error = ref(''), savedState = ref('正在载入…')
const activeId = ref('project'), openViews = ref(['project'])
const viewTabs = ref(null)
const leftOpen = ref(true), contentTab = ref('data'), rightOpen = ref(false)
const tableOpen = ref(true), tableMaximized = ref(false), mapPanel = ref(null)
const activeArea = ref('map')
const rightMode = ref('tools')
const panel = ref('catalog'), windAction = ref('spiral')
const panelTitles = { catalog: '工具箱', wind: '风螺旋', 'departure-tp': '关键位置计算',
  coordinates: '坐标转换', 'navaid-tolerance': '导航设施定位容差' }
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
      await refreshChartScene()
      if (tpEdit.value && !rows.some(r => r.point.id === tpEdit.value.pointId)) { panel.value = 'catalog'; tpEdit.value = null }
    }
  } catch (failure) { error.value = failure.message }
}
async function adoptTP(inputs, pointId) {
  const id = currentChartId.value
  const state = await request(`/charts/${id}/departure-tps` + (pointId ? `/${pointId}` : ''), pointId ? 'PUT' : 'POST', inputs)
  markDirty()
  const data = await request('/project')
  project.value.charts = data.charts
  project.value.nominal_turns = data.nominal_turns
  project.value.wind_spirals = data.wind_spirals
  project.value.vor_tolerances = data.vor_tolerances
  await refreshChartScene()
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
function selectChartPoints(ids) {
  mapSelection.value = { dataset: 'chart_points', ids }
  if (ids.length === 1) editor.value?.selectOnMap({ reference: { kind: 'chart_point', chart_id: currentChartId.value, point_id: ids[0] } })
}
function openChartData(sourceTableId = null) {
  const chart = project.value.charts.find(c => c.id === currentChartId.value)
  openTable({ id: 'chart-data:' + chart.id, kind: 'chart-data', chartId: chart.id, name: chart.name + ' · 数据' })
  const tab = tables.value.find(t => t.id === 'chart-data:' + chart.id)
  tab.sourceTableId = typeof sourceTableId === 'string' ? sourceTableId : null
  tableMaximized.value = true
}
async function chartDataChanged() {
  project.value.charts = (await request('/project')).charts
  if (currentChartId.value) chartRows.value = await request(`/charts/${currentChartId.value}/points`)
  await refreshChartScene()
  markDirty()
}
async function refreshChartScene() {
  const id = currentChartId.value
  if (!id) { scene.value = null; return }
  const result = await request(`/charts/${id}/scene`)
  if (currentChartId.value === id) scene.value = result
}
async function coordinatesApplied(id, result) {
  project.value.charts = (await request('/project')).charts
  markDirty()
  if (currentChartId.value !== id) return
  settings.value.camera = null
  scene.value = result
  chartRows.value = await request(`/charts/${currentChartId.value}/points`)
  tableMaximized.value = false; markDirty()
}
async function openChartCoordinates(id) {
  if (currentChartId.value !== id) await openView(id)
  openTool('coordinates')
}
function openChartPoints() {
  openTable({ id: 'chart-points', kind: 'chart-points', name: '本图用点' })
}
const visibleTP = computed(() => rightOpen.value && rightMode.value === 'tools' && panel.value === 'departure-tp' ? tpPreview.value : null)
const turnEditor = ref(null), spiralEditor = ref(null)
const coordinateEditor = ref(null)
const toleranceEditor = ref(null)
const toleranceMethod = ref('vor')
const vorObjectId = ref(null), vorDraft = ref(false)
const coordinateActions = computed(() => toolGroups.value.flatMap(g => g.tools).find(t => t.id === 'coordinates')?.actions || [])
const drafts = reactive({ nominal: false, spiral: false })
const tasks = reactive({ nominal: { id: 'new:project', procedureId: null }, spiral: { id: 'new:project', procedureId: null } })
const tables = ref([])
const activeTable = ref(null), selections = reactive({})
const mapSelection = ref(null), focusRequest = ref(null)
const table = computed(() => tables.value.find(item => item.id === activeTable.value))
const tableSize = computed(() => ['sequence', 'legs', 'chart-points', 'import', 'dataset'].includes(table.value?.kind) ? 60 : 32)
const procedureId = computed(() => project.value?.procedures.some(item => item.id === activeId.value) ? activeId.value : null)
const procedure = id => project.value.procedures.find(item => item.id === id)
watch(currentChartId, async id => {
  tpEdit.value = null
  chartRows.value = []
  if (!id) return
  try { const rows = await request(`/charts/${id}/points`); if (currentChartId.value === id) chartRows.value = rows }
  catch (failure) { error.value = failure.message }
})
const viewName = id => id === 'project' ? '项目数据' : (project.value.charts.find(item => item.id === id) ?? procedure(id)).name
const layers = computed(() => scene.value?.reference_layers || [])
const settings = computed(() => project.value?.map_views[currentChartId.value || activeId.value])
const activeEditor = computed(() => windAction.value === 'nominal' ? turnEditor.value : spiralEditor.value)
const editor = computed(() => {
  if (!rightOpen.value || rightMode.value !== 'tools') return null
  if (panel.value === 'coordinates') return coordinateEditor.value
  if (panel.value === 'navaid-tolerance') return toleranceEditor.value
  return panel.value === 'wind' ? activeEditor.value : null
})
const previewContext = computed(() => {
  if (!editor.value) return null
  if (panel.value === 'navaid-tolerance') return toleranceMethod.value === 'vor'
    ? { kind: 'vor', task: vorObjectId.value, view: activeId.value, project: project.value.id, inputs: editor.value.inputs } : null
  return panel.value === 'wind' ? {
    kind: windAction.value, task: tasks[windAction.value].id, view: activeId.value,
    project: project.value.id, inputs: editor.value.inputs,
  } : null
})
const { preview: drawingPreview, pending: previewPending, error: previewError,
  calculate: previewDrawing, clear: clearDrawingPreview } = useDrawingPreview(previewContext)
watch(busy, value => { if (value) clearDrawingPreview() })
async function locateDrawingPreview() {
  tableMaximized.value = false
  await nextTick()
  mapPanel.value.fitDrawingPreview()
}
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
const drawingPointPick = computed(() => panel.value === 'wind' && Boolean(editor.value?.picking))
const drawingPositions = computed(() => {
  if (panel.value !== 'wind' || !editor.value) return []
  const inputs = editor.value.inputs
  return [inputs.start, inputs.turn_point, inputs.direction_point, inputs.end?.exit_point]
    .filter(position => position?.kind === 'grid_point').map(position => position.xy)
})
const taskOwner = computed(() => {
  const id = tasks[windAction.value]?.procedureId
  return id ? procedure(id).name : '工程构造'
})
const unapplied = computed(() => drafts.nominal || drafts.spiral || legDraft.value || vorDraft.value || Object.values(dataDrafts).some(Boolean))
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
function prepareView(id) { const owner = procedure(id)?.chart_id || id; project.value.map_views[owner] ??= { layers: {}, camera: null } }
function rememberCamera() { if (mapPanel.value) settings.value.camera = mapPanel.value.getCamera() }
function cancelPick() {
  legEditor.value?.finish()
  turnEditor.value?.cancelPick(); spiralEditor.value?.cancelPick()
  coordinateEditor.value?.cancelPick(); toleranceEditor.value?.cancelPick()
}

function pickLeg(value) {
  legPicking.value = value
  if (!value) return
  turnEditor.value?.cancelPick(); spiralEditor.value?.cancelPick()
  coordinateEditor.value?.cancelPick()
  toleranceEditor.value?.cancelPick()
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
    await activateProject({ project: data, unsaved: !saved })
  } catch (failure) { error.value = failure.message; savedState.value = '载入失败' }
  finally { busy.value = false }
}
async function activateProject({ project: data, unsaved = false }) {
  cancelPick()
  vorObjectId.value = null; vorDraft.value = false; toleranceMethod.value = 'vor'
  scene.value = null
  await nextTick()
  activeId.value = 'project'; openViews.value = ['project']
  activeTable.value = null
  tables.value = []
  for (const key of Object.keys(dataDrafts)) delete dataDrafts[key]
  businessData.value = await request('/project/business-data')
  for (const state of [selections]) for (const key of Object.keys(state)) delete state[key]
  mapSelection.value = null; focusRequest.value = null; tpPreview.value = null
  rightMode.value = 'tools'; panel.value = 'catalog'; windAction.value = 'spiral'; windParameter.value = null
  for (const kind of Object.keys(tasks)) { tasks[kind] = { id: 'new:project', procedureId: null }; drafts[kind] = false }
  legPicking.value = false; legDraft.value = false
  contentTab.value = 'data'; activeArea.value = 'map'; tableOpen.value = true; tableMaximized.value = false
  data.map_views.project ??= { layers: {}, camera: null }
  project.value = data
  error.value = ''; dirty.value = unsaved; savedState.value = unsaved ? '未保存' : '已载入'
  if (data.tables.length) openProjectTable(data.tables[0].id)
}
async function openView(id) {
  if (activeId.value === id) return
  vorObjectId.value = null
  rememberCamera()
  cancelPick()
  prepareView(id)
  openViews.value = [id]
  activeId.value = id
  if (id !== 'project') tableMaximized.value = false
  mapSelection.value = null
  scene.value = null
  if (id !== 'project') {
    try { await refreshChartScene() }
    catch (failure) { error.value = failure.message }
  }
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
function openDataset(dataset, owner = procedureId.value, chartId = null, tableId = null) {
  if (tableId) return openChartData(tableId)
  if (dataset === 'leg_tracks') return openLegs(owner ? procedure(owner).chart_id : chartId ?? activeId.value, owner)
  if (dataset === 'chart_points') return openChartPoints()
  if (datasetNames[dataset]) { contentTab.value = 'data'; leftOpen.value = true }
}
function openProjectTable(id, fields = false) {
  const source = project.value.tables.find(t => t.id === id)
  const previous = tables.value.find(t => t.id === 'data:' + id)
  if (previous) { previous.fields = fields; previous.name = source.name }
  openTable({ id: 'data:' + id, kind: 'dataset', dataset: id, name: source.name, fields })
  if (activeId.value === 'project') tableMaximized.value = true
}
function openImport(target = null) {
  if (dataDrafts.import && !window.confirm('丢弃当前未导入的文件和字段设置？')) return
  importTarget.value = target
  importSession.value++
  const previous = tables.value.find(t => t.id === 'import')
  if (previous) tables.value.splice(tables.value.indexOf(previous), 1)
  delete dataDrafts.import
  openTable({ id: 'import', kind: 'import', name: '导入数据' })
  tableMaximized.value = true
  contentTab.value = 'data'
}
async function updateDataTable(source) {
  const index = project.value.tables.findIndex(t => t.id === source.id)
  if (index < 0) project.value.tables.push(source)
  else project.value.tables[index] = source
  const tab = tables.value.find(t => t.id === 'data:' + source.id)
  if (tab) tab.name = source.name
  markDirty()
  try {
    businessData.value = await request('/project/business-data')
    if (activeId.value !== 'project') await refreshChartScene()
    const chart = currentChartId.value
    if (chart) { const rows = await request(`/charts/${chart}/points`); if (currentChartId.value === chart) chartRows.value = rows }
  }
  catch (failure) { error.value = failure.message }
}
async function imported(source) {
  delete dataDrafts.import
  closeTable('import')
  await updateDataTable(source)
  openProjectTable(source.id)
}
function cancelImport() { delete dataDrafts.import; closeTable('import') }
async function removeDataTable(id) {
  project.value.tables = project.value.tables.filter(t => t.id !== id)
  delete dataDrafts['data:' + id]
  closeTable('data:' + id)
  markDirty()
  try { businessData.value = await request('/project/business-data'); if (activeId.value !== 'project') await refreshChartScene() }
  catch (failure) { error.value = failure.message }
}
function selectCatalog(id) { openView(id) }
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
function openSequence() {
  const entry = { id: 'sequence', kind: 'sequence', name: '程序点序', procedureId: procedureId.value }
  const previous = tables.value.find(item => item.id === entry.id)
  if (previous) Object.assign(previous, entry)
  openTable(entry)
}
function updateSequence({ procedureId: owner, items }) { procedure(owner).point_sequence = items; markDirty() }
function activateTable(item) {
  if (item.kind === 'sequence') openView(item.procedureId)
  if (item.kind === 'chart-data') openView(item.chartId)
  activeTable.value = item.id
}
function closeTable(id) {
  if (dataDrafts[id] && !window.confirm('丢弃此表未应用的编辑？')) return
  delete dataDrafts[id]
  const index = tables.value.findIndex(item => item.id === id)
  if (index < 0) return
  tables.value.splice(index, 1)
  if (activeTable.value === id) activeTable.value = tables.value[Math.min(index, tables.value.length - 1)]?.id
  if (!tables.value.length) tableOpen.value = false
}
function selectRecord(dataset, id, owner = procedureId.value) {
  let reference
  if (dataset === 'chart_points') return openChartPoints()
  const selection = { dataset, id, reference }
  selections['data:' + dataset] = id
  if (editor.value?.selectOnMap(selection)) { mapSelection.value = selection; return }
  mapSelection.value = selection
}
function selectOnMap(selection) {
  if (busy.value) return
  if (selection.dataset === 'chart_points') { mapSelection.value = selection; if (!editor.value?.selectOnMap(selection)) openChartPoints(); return }
  if (legPicking.value) { legEditor.value.selectOnMap(selection); return }
  if (picking.value) {
    if (selection.reference?.kind === 'grid_point') {
      editor.value.selectOnMap(selection)
      mapSelection.value = null
    } else selectRecord(selection.dataset, selection.id)
    return
  }
  if (selection.dataset === 'vor_tolerances') { openObject('vor', selection.id); return }
  const kind = Object.keys(methods).find(key => methods[key].collection === selection.dataset)
  if (kind) { openObject(kind, selection.id); return }
  const owner = selection.procedureId ?? procedureId.value
  selectRecord(selection.dataset, selection.id, owner)
  if (selection.dataset !== 'airport') openDataset(selection.dataset, owner, selection.chartId)
  activeArea.value = 'map'
}
async function locate(selection = mapSelection.value, owner = procedureId.value) {
  if (!selection) return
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
async function activateDesign(kind, task) {
  const parameters = { ...toolParameters.value }
  windParameter.value = parameters.wind_kt
  cancelPick()
  windAction.value = kind
  tasks[kind] = task
  panel.value = 'wind'
  rightMode.value = 'tools'
  rightOpen.value = true
  await nextTick()
  activeEditor.value.initializeParameters(parameters)
}
function newDesign(kind = windAction.value) {
  return activateDesign(kind, { id: 'new:' + activeId.value, procedureId: procedureId.value })
}
function switchAction(kind) {
  if (kind === windAction.value) return
  const task = tasks[kind]
  const viewId = task.id.startsWith('new:') ? task.id.slice(4) : task.procedureId ?? 'project'
  return viewId === activeId.value ? activateDesign(kind, task) : newDesign(kind)
}
async function locateTP() {
  tableMaximized.value = false
  await nextTick()
  mapPanel.value.fitPreview()
}
function openTool(id = 'wind_spiral') {
  if (id !== 'coordinates') { error.value = '该工具尚未接入航图坐标，将按工具逐项接入。'; return }
  cancelPick(); panel.value = 'coordinates'; rightMode.value = 'tools'; rightOpen.value = true
}
function openObject(kind, id) {
  if (kind === 'vor') {
    const object = project.value.vor_tolerances.find(item => item.id === id)
    if (object.chart_id !== currentChartId.value) openView(object.chart_id || 'project')
    cancelPick(); vorObjectId.value = id; toleranceMethod.value = 'vor'; panel.value = 'navaid-tolerance'; rightMode.value = 'tools'; rightOpen.value = true
    mapSelection.value = { dataset: 'vor_tolerances', id }
    return
  }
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
  markDirty()
  openObject(kind, state.object.id)
}
function applyVor(state) {
  const records = project.value.vor_tolerances
  const index = records.findIndex(item => item.id === state.object.id)
  if (index < 0) records.push(state.object)
  else records[index] = state.object
  scene.value.vor_tolerances = [...scene.value.vor_tolerances.filter(item => item.id !== state.object.id), state.map_construction]
  markDirty(); openObject('vor', state.object.id)
}
function removeVor(id) {
  project.value.vor_tolerances = project.value.vor_tolerances.filter(item => item.id !== id)
  scene.value.vor_tolerances = scene.value.vor_tolerances.filter(item => item.id !== id)
  vorObjectId.value = null; mapSelection.value = null; markDirty()
}
function removeDesign(kind, id) {
  const method = methods[kind]
  project.value[method.collection] = project.value[method.collection].filter(item => item.id !== id)
  scene.value[method.geometry] = scene.value[method.geometry].filter(item => item.id !== id)
  mapSelection.value = null
  newDesign(kind)
  markDirty()
}
function applyCatalog({ action, target, result }) {
  cancelPick()
  if (action === 'addChart') {
    project.value.charts.push(result)
    contentTab.value = 'procedure'
    selectCatalog(result.id)
  } else if (action === 'addProcedure') {
    project.value.procedures.push(result)
    openView(result.id)
    openSequence()
  } else if (action === 'rename' || action === 'move') {
    if (target.kind === 'project') project.value.name = result.name
    else {
      const records = target.kind === 'chart' ? project.value.charts : project.value.procedures
      records[records.findIndex(item => item.id === target.id)] = result
      for (const item of tables.value) {
        if (item.kind === 'legs' && (item.procedureId || item.chartId) === target.id) { item.name = result.name + ' · 航段'; if (action === 'move') item.chartId = result.chart_id }
      }
    }
  } else if (action === 'remove') {
    const owners = project.value.procedures.filter(p => target.kind === 'chart' ? p.chart_id === target.id : p.id === target.id).map(p => p.id)
    const removed = new Set([target.id, ...owners])
    if (removed.has(activeId.value)) openView('project')
    openViews.value = openViews.value.filter(id => !removed.has(id))
    for (const item of [...tables.value]) if (removed.has(item.procedureId) || removed.has(item.chartId)) closeTable(item.id)
    for (const kind of Object.keys(methods)) {
      if (removed.has(tasks[kind].procedureId)) { tasks[kind] = { id: 'new:project', procedureId: null }; drafts[kind] = false }
      const method = methods[kind]
      project.value[method.collection] = project.value[method.collection].filter(item => !removed.has(item.procedure_id))
      const ids = new Set(project.value[method.collection].map(item => item.id))
      scene.value[method.geometry] = scene.value[method.geometry].filter(item => ids.has(item.id))
    }
    project.value.procedures = project.value.procedures.filter(p => !removed.has(p.id))
    project.value.charts = project.value.charts.filter(c => !removed.has(c.id))
    if (target.kind === 'chart') {
      project.value.vor_tolerances = project.value.vor_tolerances.filter(item => item.chart_id !== target.id)
      scene.value.vor_tolerances = scene.value.vor_tolerances.filter(item => item.chart_id !== target.id)
    }
    scene.value.leg_tracks = scene.value.leg_tracks.filter(t => !removed.has(t.chart_id))
    for (const id of removed) { delete project.value.map_views[id];  }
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
  else if (id === 'table') { if (!table.value) currentChartId.value ? openChartPoints() : openDataset('fixes'); else tableOpen.value = !tableOpen.value }
  else if (id === 'clear') { mapSelection.value = null; for (const key of Object.keys(selections)) selections[key] = null }
  else if (id === 'locate') locate()
  else if (id === 'fit' && activeId.value !== 'project') { tableMaximized.value = false; nextTick(() => mapPanel.value?.fitAll()) }
  else if (id === 'airport' && activeId.value !== 'project') { tableMaximized.value = false; nextTick(() => mapPanel.value?.fitAirport()) }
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
    <WorkspaceToolbar v-if="project" :has-selection="!!mapSelection" :map-active="activeId !== 'project'"
      :left-open="leftOpen" :right-open="rightOpen && rightMode === 'tools'" :table-open="tableOpen" :table-active="false" :selected-count="0"
      @command="command" />
    <div v-if="error" class="app-error" role="alert">{{ error }}<button aria-label="关闭错误提示" @click="error = ''">×</button></div>
    <main v-if="!project && !busy" class="empty-project">
      <h1>尚未打开项目</h1><div><button @click="projectFiles.newProject()">新建项目</button><button @click="projectFiles.openProject()">打开项目</button></div>
    </main>
    <WorkspaceLayout v-if="project && businessData" :left-open="leftOpen" :right-open="rightOpen">
      <template #contents>
        <aside class="contents-pane" aria-label="内容窗格">
          <header class="pane-heading"><strong>内容</strong><button aria-label="收起内容" @click="leftOpen = false"><UiIcon name="close" /></button></header>
          <nav class="content-tabs" aria-label="内容分类">
            <button v-for="(name, key) in { data: '目录', procedure: '程序', layers: '图层' }" :key="key" :aria-pressed="contentTab === key" @click="contentTab = key">{{ name }}</button>
          </nav>
          <ProjectContents v-show="contentTab !== 'layers'" :project="drawingProject" :active-id="activeId" :section="contentTab" :selection="mapSelection" :busy="busy"
            @sequence="openSequence" @chart-data="openChartData" @chart-points="openChartPoints" @dataset="openProjectTable" @import="openImport" @data-changed="updateDataTable" @data-removed="removeDataTable" @view="selectCatalog" @object="openObject" @catalog-updated="applyCatalog" @busy="busy = $event" />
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
              <div v-if="activeId === 'project'" class="empty-project"><h2>项目数据</h2><button @click="openImport()">导入数据…</button></div>
              <div v-else-if="!scene?.frame" class="empty-project"><button @click="openTool('coordinates')">设置航图坐标</button></div>
              <DesignMap v-else :key="currentChartId + scene.frame.id" ref="mapPanel" :scene="scene" :layers="layers" :settings="settings" :view-id="activeId"
                :preview="visibleTP" :drawing-preview="drawingPreview" :picking="picking" :drawing-point-pick="drawingPointPick" :drawing-positions="drawingPositions" :selection="mapSelection" :focus-request="focusRequest" @select="selectOnMap" @pointerdown="activeArea = 'map'" />
            </Pane>
            <Pane v-if="tableOpen && table" :size="tableMaximized ? 100 : tableSize" :min-size="20">
              <section class="table-pane" @focusin="activeArea = 'table'" @pointerdown="activeArea = 'table'">
                <nav class="document-tabs table-tabs" aria-label="表格标签">
                  <div v-for="item in tables" :key="item.id" class="document-tab" :class="{ active: activeTable === item.id }">
                    <button :aria-current="activeTable === item.id ? 'page' : undefined" @click="activateTable(item)">{{ item.name }}</button>
                    <button :aria-label="'关闭表格 ' + item.name" @click="closeTable(item.id)">×</button>
                  </div>
                  <button class="table-maximize" :aria-label="tableMaximized ? '还原表格' : '最大化表格'" @click="tableMaximized = !tableMaximized"><UiIcon name="expand" /></button>
                </nav>
                <KeepAlive>
                  <DataImport v-if="table.kind === 'import'" :key="project.id + ':import:' + importSession" :project="project" :target="importTarget" :busy="busy" @busy="busy = $event" @imported="imported" @draft-change="dataDrafts.import = $event" @cancel="cancelImport" />
                  <ChartData v-else-if="table.kind === 'chart-data'" :key="table.id" :project="project" :chart-id="table.chartId" :scene="scene" :source-table-id="table.sourceTableId" @table-selected="table.sourceTableId = $event" :busy="busy" @coordinates="openChartCoordinates(table.chartId)" @busy="busy = $event" @updated="chartDataChanged" @source="openProjectTable" />
                  <DatasetView v-else-if="table.kind === 'dataset'" :key="table.id" :table="project.tables.find(t => t.id === table.dataset)" :show-fields="table.fields" :busy="busy"
                    @updated="updateDataTable" @busy="busy = $event" @draft-change="dataDrafts[table.id] = $event" @append="openImport" />
                  <ChartPoints v-else-if="table.kind === 'chart-points' && currentChartId" :key="currentChartId" :project="drawingProject" :chart-id="currentChartId" :rows="chartRows" :busy="busy" @busy="busy = $event" @updated="refreshChartPoints" @data="openChartData" @edit-tp="editTP" @select="selectChartPoints" @locate="locate({ dataset: 'chart_points', ids: $event })" />
                  <PointSequence v-else-if="table.kind === 'sequence'" :key="table.procedureId" :procedure-id="table.procedureId" :points="chartRows" :busy="busy" @busy="busy = $event" @updated="updateSequence" @locate="locate({ dataset: 'chart_points', id: $event })" />
                  <LegTable ref="legEditor" v-else-if="table.kind === 'legs'" :key="'legs:' + (table.procedureId || table.chartId)" :project="drawingProject" :scene="scene" :chart-id="table.chartId" :procedure-id="table.procedureId" :selection="mapSelection" :busy="busy"
                    @new-turn="openView(table.procedureId); newDesign('nominal')" @edit-turn="openObject('nominal', $event)"
                    @select-turn="openView(table.procedureId || table.chartId); mapSelection = { dataset: 'nominal_turns', id: $event }"
                    @locate-turn="locate({ dataset: 'nominal_turns', id: $event })"
                    @updated="applyLeg" @busy="busy = $event" @picking="pickLeg" @draft-change="legDraft = $event" @select="openView(table.procedureId || table.chartId); mapSelection = { dataset: 'leg_tracks', id: $event }"
                    @locate="openView(table.procedureId || table.chartId); locate({ dataset: 'leg_tracks', id: $event })" />
                </KeepAlive>
              </section>
            </Pane>
          </Splitpanes>
        </main>
      <template #tools>
        <aside class="task-pane">
          <header class="pane-heading"><strong>{{ rightMode === 'properties' ? '属性' : panelTitles[panel] }}</strong>
            <button aria-label="收起工具窗格" @click="rightOpen = false; cancelPick()"><UiIcon name="close" /></button></header>
          <ToolCatalog v-show="rightMode === 'tools' && panel === 'catalog'" :groups="toolGroups" @open="openTool" />
          <ChartCoordinates v-if="panel === 'coordinates'" v-show="rightMode === 'tools'" :key="currentChartId" :project="project" :chart-id="currentChartId" :busy="busy" @busy="busy = $event" @applied="coordinatesApplied" @back="panel = 'catalog'" />
          <NavaidTolerance v-if="panel === 'navaid-tolerance'" ref="toleranceEditor" v-model:method="toleranceMethod" v-show="rightMode === 'tools'" :key="activeId + ':' + (vorObjectId || 'new')" :project="drawingProject" :chart-id="currentChartId" :active="rightOpen && rightMode === 'tools'" :busy="busy"
            :object="project.vor_tolerances.find(item => item.id === vorObjectId)" :preview-result="drawingPreview?.kind === 'vor' ? drawingPreview.result : null" :pending="previewPending" :error="previewError"
            @preview="previewDrawing" @locate="locateDrawingPreview" @back="panel = 'catalog'" @new="vorObjectId = null" @busy="busy = $event" @applied="applyVor" @removed="removeVor" @draft-change="vorDraft = $event" />
          <DepartureTP v-if="panel === 'departure-tp'" v-show="rightMode === 'tools'" :key="activeId + (tpEdit?.pointId || 'new')" :editing="tpEdit" :project="drawingProject" :chart-id="currentChartId" :adopt="adoptTP" :busy="busy"
            @busy="busy = $event" @preview="tpPreview = $event" @locate="locateTP" @back="panel = 'catalog'" />
          <section v-show="rightMode === 'tools' && panel === 'wind'" class="wind-workspace" aria-label="风螺旋工具">
            <div class="task-context"><button aria-label="返回工具目录" @click="panel = 'catalog'; cancelPick()"><UiIcon name="back" /></button><span>{{ taskOwner }}</span>
              <button :disabled="busy" @click="newDesign(windAction)">新建</button></div>
            <div class="wind-body">
              <TurnPerformance :inputs="toolParameters" :drawing-busy="busy" @edit="editParameter" />
              <label class="drawing-action">绘制内容<select :value="windAction" :disabled="busy" @change="switchAction($event.target.value)"><option value="nominal">标称航迹</option><option value="spiral">风螺旋</option></select></label>
            <NominalTurn v-show="windAction === 'nominal'" ref="turnEditor" :project="drawingProject" :scene="scene" :object-id="tasks.nominal.id" :procedure-id="tasks.nominal.procedureId" :busy="busy" :preview-result="drawingPreview?.kind === 'nominal' ? drawingPreview.result : null"
              @busy="busy = $event" @applied="applyDesign('nominal', $event)" @removed="removeDesign('nominal', $event)" @draft-change="drafts.nominal = $event" />
            <SingleWindSpiral v-show="windAction === 'spiral'" ref="spiralEditor" :project="drawingProject" :scene="scene" :object-id="tasks.spiral.id" :procedure-id="tasks.spiral.procedureId" :busy="busy" :preview-result="drawingPreview?.kind === 'spiral' ? drawingPreview.result : null"
              @busy="busy = $event" @applied="applyDesign('spiral', $event)" @removed="removeDesign('spiral', $event)" @draft-change="drafts.spiral = $event" />
              <p v-if="previewError" class="error-message" role="alert">{{ previewError }}</p>
            </div>
            <footer class="nominal-actions drawing-actions">
              <button v-if="activeEditor?.object" class="danger-text" :disabled="busy" @click="activeEditor.remove()">删除</button>
              <button :disabled="busy || previewPending || !scene" :title="!scene ? '打开航图后绘制' : ''" @click="previewDrawing">{{ previewPending ? '预览中…' : '预览' }}</button>
              <button :disabled="!drawingPreview" @click="locateDrawingPreview">定位预览</button>
              <button :disabled="busy || !activeEditor?.changed" @click="activeEditor.reset()">还原</button>
              <button class="primary" :disabled="busy || !scene || (activeEditor?.object && !activeEditor.changed)" :title="!scene ? '打开航图后绘制' : ''" @click="activeEditor.submit()">{{ busy ? '处理中…' : activeEditor?.object ? '更新' : '生成' }}</button>
            </footer>
          </section>
          <nav class="dock-tabs" aria-label="右侧窗格">
            <button :aria-pressed="rightMode === 'tools'" @click="rightMode = 'tools'">工具</button>
          </nav>
        </aside>
      </template>
    </WorkspaceLayout>
    <footer class="app-status"><span>{{ project?.airport.icao }}</span><span>{{ project ? viewName(activeId) : '项目' }}</span><span class="toolbar-end">{{ activeId === 'project' ? project?.geographic_datum : '米' }}</span></footer>
  </div>
</template>
