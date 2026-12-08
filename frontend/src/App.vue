<script setup>
import { computed, nextTick, onMounted, onUnmounted, reactive, ref, watch } from 'vue'
import { Splitpanes, Pane } from 'splitpanes'
import 'splitpanes/dist/splitpanes.css'
import { request } from './api'
import { datasetNames, pathName } from './display'
import { workspaceLayers, initializeLayers } from './workspaceLayers'
import UiIcon from './components/UiIcon.vue'
import WorkspaceRibbon from './components/WorkspaceRibbon.vue'
import ProjectContents from './components/ProjectContents.vue'
import LayerContents from './components/LayerContents.vue'
import ToolCatalog from './components/ToolCatalog.vue'
import DatasetView from './components/DatasetView.vue'
import ProcedurePoints from './components/ProcedurePoints.vue'
import PathEditor from './components/PathEditor.vue'
import DesignMap from './components/DesignMap.vue'
import TurnPerformance from './components/TurnPerformance.vue'
import NominalTurn from './components/NominalTurn.vue'
import SingleWindSpiral from './components/SingleWindSpiral.vue'

const project = ref(null), scene = ref(null)
const busy = ref(false), dirty = ref(false), error = ref(''), savedState = ref('正在载入…')
const activeId = ref('project'), openViews = ref(['project'])
const projectOpen = ref(window.innerWidth >= 1100), layersOpen = ref(true), rightOpen = ref(true)
const tableOpen = ref(true), tableMaximized = ref(false), mapPanel = ref(null)
const panel = ref('catalog'), windAction = ref('spiral')
const turnEditor = ref(null), spiralEditor = ref(null)
const drafts = reactive({ nominal: false, spiral: false })
const tasks = reactive({ nominal: { id: 'new:project', procedureId: null }, spiral: { id: 'new:project', procedureId: null } })
const tables = ref([{ id: 'data:fixes', kind: 'dataset', dataset: 'fixes', name: '定位点' }])
const activeTable = ref('data:fixes'), selections = reactive({})
const mapSelection = ref(null), focusRequest = ref(null)
const table = computed(() => tables.value.find(item => item.id === activeTable.value))
const procedureId = computed(() => activeId.value === 'project' ? null : activeId.value)
const procedure = id => project.value.procedures.find(item => item.id === id)
const viewName = id => id === 'project' ? '工程总览' : procedure(id).name
const layers = computed(() => project.value && scene.value ? workspaceLayers(project.value, scene.value, procedureId.value) : [])
const settings = computed(() => project.value?.map_views[activeId.value])
const editor = computed(() => panel.value === 'wind' ? (windAction.value === 'nominal' ? turnEditor.value : windAction.value === 'spiral' ? spiralEditor.value : null) : null)
const picking = computed(() => Boolean(editor.value?.picking))
const taskOwner = computed(() => {
  const id = tasks[windAction.value]?.procedureId
  return id ? procedure(id).name : '工程构造'
})
const unapplied = computed(() => drafts.nominal || drafts.spiral)
const status = computed(() => (dirty.value ? '未保存' : savedState.value) + (unapplied.value ? ' · 参数未应用' : ''))
const methods = {
  nominal: { collection: 'nominal_turns', geometry: 'nominal_tracks', response: 'map_track' },
  spiral: { collection: 'wind_spirals', geometry: 'wind_spirals', response: 'map_spiral' },
}
watch(layers, value => { if (settings.value) initializeLayers(settings.value, value) }, { flush: 'sync' })
function markDirty() { dirty.value = true }
function prepareView(id) { project.value.map_views[id] ??= { layers: {}, camera: null } }
function rememberCamera() { if (mapPanel.value) settings.value.camera = mapPanel.value.getCamera() }
function cancelPick() { turnEditor.value?.cancelPick(); spiralEditor.value?.cancelPick() }

async function load() {
  busy.value = true
  try {
    const [data, geometry] = await Promise.all([request('/project'), request('/map')])
    data.map_views.project ??= { layers: {}, camera: null }
    project.value = data
    scene.value = geometry
    savedState.value = '已载入'
  } catch (failure) { error.value = failure.message; savedState.value = '载入失败' }
  finally { busy.value = false }
}
function openView(id) {
  if (activeId.value === id) return
  rememberCamera()
  cancelPick()
  prepareView(id)
  if (!openViews.value.includes(id)) openViews.value.push(id)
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
}
function openDataset(dataset, owner = procedureId.value) {
  if (dataset === 'procedure_points') {
    if (!owner) return
    openView(owner)
    openTable({ id: 'points:' + owner, kind: 'points', procedureId: owner, name: procedure(owner).name + ' · 用点' })
  } else if (datasetNames[dataset]) openTable({ id: 'data:' + dataset, kind: 'dataset', dataset, name: datasetNames[dataset] })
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
  if (dataset === 'procedure_points') reference = procedure(owner).point_uses.find(item => item.id === id).position_ref
  const selection = { dataset, id, reference }
  selections[dataset === 'procedure_points' ? 'points:' + owner : 'data:' + dataset] = id
  if (editor.value?.selectOnMap(selection)) { mapSelection.value = selection; return }
  if (dataset === 'procedure_points') openView(owner)
  mapSelection.value = selection
}
function selectOnMap(selection) {
  if (busy.value) return
  if (editor.value?.selectOnMap(selection)) { mapSelection.value = selection; return }
  const kind = Object.keys(methods).find(key => methods[key].collection === selection.dataset)
  if (kind) { openObject(kind, selection.id); return }
  selectRecord(selection.dataset, selection.id)
  if (selection.dataset !== 'airport') openDataset(selection.dataset)
}
async function locate(selection = mapSelection.value, owner = procedureId.value) {
  if (!selection) return
  if (selection.dataset === 'procedure_points') openView(owner)
  tableMaximized.value = false
  for (const layer of layers.value) {
    if (layer.dataset === selection.dataset && layer.items.some(item => item.id === selection.id) && !settings.value.layers[layer.id].visible) {
      settings.value.layers[layer.id].visible = true
      markDirty()
    }
  }
  await nextTick()
  focusRequest.value = { ...selection }
}
function newDesign(kind = 'spiral') {
  cancelPick()
  windAction.value = kind
  tasks[kind] = { id: 'new:' + activeId.value, procedureId: procedureId.value }
  panel.value = 'wind'
  rightOpen.value = true
}
function switchAction(kind) {
  cancelPick()
  windAction.value = kind
  if (kind !== 'performance' && tasks[kind].id.startsWith('new:')) tasks[kind] = { id: 'new:' + activeId.value, procedureId: procedureId.value }
}
function openObject(kind, id) {
  const object = project.value[methods[kind].collection].find(item => item.id === id)
  openView(object.procedure_id ?? 'project')
  cancelPick()
  tasks[kind] = { id, procedureId: object.procedure_id }
  panel.value = 'wind'; windAction.value = kind; rightOpen.value = true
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
async function save() {
  if (busy.value) return
  busy.value = true; error.value = ''
  try {
    rememberCamera()
    await request('/project/map-views', 'PUT', project.value.map_views)
    await request('/project/save', 'POST', {})
    dirty.value = false; savedState.value = '已保存'
  } catch (failure) { error.value = failure.message; savedState.value = '保存失败' }
  finally { busy.value = false }
}
function command(id) {
  if (datasetNames[id]) openDataset(id)
  else if (id === 'save') save()
  else if (id === 'project') openView('project')
  else if (id === 'points') openDataset('procedure_points')
  else if (id === 'new') newDesign()
  else if (id === 'tools') { panel.value = 'catalog'; rightOpen.value = true; cancelPick() }
  else if (id === 'projectPane') projectOpen.value = !projectOpen.value
  else if (id === 'layersPane') layersOpen.value = !layersOpen.value
  else if (id === 'right') { rightOpen.value = !rightOpen.value; cancelPick() }
  else if (id === 'table') { if (!table.value) openDataset(procedureId.value ? 'procedure_points' : 'fixes'); else tableOpen.value = !tableOpen.value }
  else if (id === 'clear') { mapSelection.value = null; for (const key of Object.keys(selections)) selections[key] = null }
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
      <UiIcon name="curve" /><strong>飞行程序设计</strong><span v-if="project">— {{ project.airport.icao }}</span>
      <button title="保存工程 (Ctrl+S)" aria-label="保存工程" :disabled="!project || busy" @click="save"><UiIcon name="save" /></button>
      <span class="save-status" role="status">{{ status }}</span>
    </header>
    <WorkspaceRibbon v-if="project" :busy="busy" :has-selection="!!mapSelection" :editing="panel === 'wind'"
      :project-open="projectOpen" :layers-open="layersOpen" :right-open="rightOpen" :table-open="tableOpen" @command="command" />
    <div v-if="error" class="app-error" role="alert">{{ error }}<button aria-label="关闭错误提示" @click="error = ''">×</button></div>
    <Splitpanes v-if="project && scene" class="desktop-panes" :maximize-panes="false">
      <Pane v-if="projectOpen || layersOpen" :size="20" :min-size="16" :max-size="32">
        <Splitpanes horizontal class="navigation-panes" :maximize-panes="false">
          <Pane v-if="projectOpen" :size="layersOpen ? 35 : 100" :min-size="25">
            <aside class="contents-pane" aria-label="工程窗格">
              <header class="pane-heading"><strong>工程目录</strong><button aria-label="收起工程目录" @click="projectOpen = false"><UiIcon name="close" /></button></header>
              <ProjectContents :project="project" :active-id="activeId" @dataset="openDataset" @view="openView" @path="openPath" />
            </aside>
          </Pane>
          <Pane v-if="layersOpen" :size="projectOpen ? 65 : 100" :min-size="30">
            <aside class="contents-pane" aria-label="图层窗格">
              <header class="pane-heading"><strong>图层</strong><span class="pane-context">{{ viewName(activeId) }}</span>
                <button aria-label="收起图层" @click="layersOpen = false"><UiIcon name="close" /></button></header>
              <LayerContents :key="activeId" :layers="layers" :settings="settings" :selection="mapSelection" :busy="busy"
                @changed="markDirty" @table="openDataset" @object="openObject" @locate="locateLayer" />
            </aside>
          </Pane>
        </Splitpanes>
      </Pane>
      <Pane :size="55" :min-size="28">
        <main class="document-area">
          <nav class="document-tabs" aria-label="图面标签">
            <div v-for="id in openViews" :key="id" class="document-tab" :class="{ active: activeId === id }">
              <button :aria-current="activeId === id ? 'page' : undefined" @click="openView(id)">{{ viewName(id) }}</button>
              <button v-if="id !== 'project'" :aria-label="'关闭图面 ' + viewName(id)" @click="closeView(id)">×</button>
            </div>
          </nav>
          <Splitpanes horizontal class="map-table-panes" :maximize-panes="false">
            <Pane :size="tableMaximized ? 0 : tableOpen ? 60 : 100" :min-size="tableMaximized ? 0 : 25">
              <DesignMap ref="mapPanel" :scene="scene" :layers="layers" :settings="settings" :view-id="activeId"
                :picking="picking" :selection="mapSelection" :focus-request="focusRequest" @select="selectOnMap" />
            </Pane>
            <Pane v-if="tableOpen && table" :size="tableMaximized ? 100 : 40" :min-size="20">
              <section class="table-pane">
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
                  <ProcedurePoints v-else-if="table.kind === 'points'" :key="table.id" :project="project" :procedure="procedure(table.procedureId)" :selected="selections[table.id]"
                    @select="selectRecord('procedure_points', $event, table.procedureId)" @locate="locate({ dataset: 'procedure_points', id: $event }, table.procedureId)" />
                  <PathEditor v-else :key="table.id" :project="project" :procedure="procedure(table.procedureId)" :path="procedure(table.procedureId).paths.find(item => item.id === table.pathId)"
                    :busy="busy" @updated="applyPath" @busy="busy = $event" @select="selectRecord('procedure_points', $event, table.procedureId)" />
                </KeepAlive>
              </section>
            </Pane>
          </Splitpanes>
        </main>
      </Pane>
      <Pane v-show="rightOpen" :size="rightOpen ? 28 : 0" :min-size="rightOpen ? 23 : 0" :max-size="rightOpen ? 48 : 0">
        <aside class="task-pane">
          <header class="pane-heading"><strong>{{ panel === 'catalog' ? '工具箱' : '风螺旋' }}</strong>
            <button aria-label="收起工具窗格" @click="rightOpen = false; cancelPick()"><UiIcon name="close" /></button></header>
          <ToolCatalog v-show="panel === 'catalog'" @open="newDesign()" />
          <div v-show="panel === 'wind'" class="wind-workspace">
            <div class="task-context"><button aria-label="返回工具目录" @click="panel = 'catalog'; cancelPick()"><UiIcon name="back" /></button><span>{{ taskOwner }}</span>
              <button :disabled="busy || windAction === 'performance'" @click="newDesign(windAction)">新建</button></div>
            <div class="action-tabs" aria-label="风螺旋动作">
              <button v-for="(label, kind) in { nominal: '标称航迹', spiral: '单螺旋', performance: '转弯参数' }" :key="kind" :disabled="busy" :aria-pressed="windAction === kind" @click="switchAction(kind)">{{ label }}</button>
              <button disabled title="尚未接入">双</button><button disabled title="尚未接入">三</button>
            </div>
            <NominalTurn v-show="windAction === 'nominal'" ref="turnEditor" :project="project" :object-id="tasks.nominal.id" :procedure-id="tasks.nominal.procedureId" :busy="busy"
              @busy="busy = $event" @applied="applyDesign('nominal', $event)" @removed="removeDesign('nominal', $event)" @draft-change="drafts.nominal = $event" />
            <SingleWindSpiral v-show="windAction === 'spiral'" ref="spiralEditor" :project="project" :object-id="tasks.spiral.id" :procedure-id="tasks.spiral.procedureId" :busy="busy"
              @busy="busy = $event" @applied="applyDesign('spiral', $event)" @removed="removeDesign('spiral', $event)" @draft-change="drafts.spiral = $event" />
            <TurnPerformance v-show="windAction === 'performance'" />
          </div>
        </aside>
      </Pane>
    </Splitpanes>
    <footer class="app-status"><span>{{ project?.airport.icao }}</span><span>{{ project ? viewName(activeId) : '载入工程' }}</span><span class="toolbar-end">米</span></footer>
  </div>
</template>
