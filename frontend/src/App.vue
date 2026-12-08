<script setup>
import { computed, nextTick, onMounted, onUnmounted, reactive, ref } from 'vue'
import { request } from './api'
import { datasetNames, pathName } from './display'
import DatasetView from './components/DatasetView.vue'
import PathEditor from './components/PathEditor.vue'
import DesignMap from './components/DesignMap.vue'
import TurnPerformance from './components/TurnPerformance.vue'
import NominalTurn from './components/NominalTurn.vue'
import SingleWindSpiral from './components/SingleWindSpiral.vue'

const project = ref(null)
const view = ref({ kind: 'dataset', dataset: 'fixes' })
const busy = ref(false)
const dirty = ref(false)
const status = ref('正在载入…')
const error = ref('')
const scene = ref(null)
const tool = ref(null)
const turnId = ref('new')
const turnEditor = ref(null)
const turnDrafts = ref(false)
const spiralId = ref('new')
const spiralEditor = ref(null)
const spiralDrafts = ref(false)
const geometricTool = computed(() => ['nominal', 'spiral'].includes(tool.value))
const activeEditor = computed(() => tool.value === 'spiral' ? spiralEditor.value : turnEditor.value)
const layout = ref('split')
const split = ref(50)
const area = ref(null)
const mapSelection = ref(null)
const focusRequest = ref(null)
const selected = reactive({ obstacles: null, fixes: null, runways: null, navaids: null })
const procedure = computed(() => project.value?.procedures.find(item => item.id === view.value.procedureId))
const path = computed(() => procedure.value?.paths.find(item => item.id === view.value.pathId))

async function load() {
  error.value = ''
  busy.value = true
  try {
    project.value = await request('/project')
    scene.value = await request('/map')
    status.value = '已载入'
  } catch (failure) {
    error.value = failure.message
    status.value = '载入失败'
  } finally {
    busy.value = false
  }
}

function openDataset(dataset) {
  tool.value = null
  cancelPick()
  view.value = { kind: 'dataset', dataset }
  if (layout.value === 'map') layout.value = 'split'
  mapSelection.value = selected[dataset] ? { dataset, id: selected[dataset] } : null
}

function openPath(procedureId, pathId) {
  tool.value = null
  cancelPick()
  view.value = { kind: 'path', procedureId, pathId }
  if (layout.value === 'map') layout.value = 'split'
  mapSelection.value = null
}

function selectRecord(dataset, id) {
  selected[dataset] = id
  mapSelection.value = { dataset, id }
}

function selectOnMap(selection) {
  if (busy.value) return
  if (geometricTool.value && activeEditor.value.selectOnMap(selection)) {
    mapSelection.value = selection
    return
  }
  if (selection.dataset === 'nominal_turns') {
    openTurn(selection.id)
    return
  }
  if (selection.dataset === 'wind_spirals') {
    openSpiral(selection.id)
    return
  }
  mapSelection.value = selection
  if (geometricTool.value) return
  if (selection.dataset !== 'airport') {
    selected[selection.dataset] = selection.id
    view.value = { kind: 'dataset', dataset: selection.dataset }
  } else if (view.value.kind === 'dataset') {
    selected[view.value.dataset] = null
  }
}

function cancelPick() {
  turnEditor.value?.cancelPick()
  spiralEditor.value?.cancelPick()
}

async function openSpiral(id = 'new') {
  cancelPick()
  tool.value = 'spiral'
  spiralId.value = id
  if (id !== 'new') {
    mapSelection.value = { dataset: 'wind_spirals', id }
    await nextTick()
    focusRequest.value = { dataset: 'wind_spirals', id }
  }
}

async function applySpiral(state) {
  const spirals = project.value.wind_spirals
  const index = spirals.findIndex(item => item.id === state.object.id)
  if (index === -1) spirals.push(state.object)
  else spirals[index] = state.object
  scene.value.wind_spirals = [...scene.value.wind_spirals.filter(item => item.id !== state.object.id), state.map_spiral]
  dirty.value = true
  status.value = '未保存'
  await openSpiral(state.object.id)
}

function removeSpiral(id) {
  project.value.wind_spirals = project.value.wind_spirals.filter(item => item.id !== id)
  scene.value.wind_spirals = scene.value.wind_spirals.filter(item => item.id !== id)
  mapSelection.value = null
  spiralId.value = 'new'
  dirty.value = true
  status.value = '未保存'
}

async function openTurn(id = 'new') {
  cancelPick()
  tool.value = 'nominal'
  turnId.value = id
  if (id !== 'new') {
    mapSelection.value = { dataset: 'nominal_turns', id }
    await nextTick()
    focusRequest.value = { dataset: 'nominal_turns', id }
  }
}

async function applyTurn(state) {
  const turns = project.value.nominal_turns
  const index = turns.findIndex(item => item.id === state.object.id)
  if (index === -1) turns.push(state.object)
  else turns[index] = state.object
  scene.value.nominal_tracks = [...scene.value.nominal_tracks.filter(item => item.id !== state.object.id), state.map_track]
  dirty.value = true
  status.value = '未保存'
  await openTurn(state.object.id)
}

function removeTurn(id) {
  project.value.nominal_turns = project.value.nominal_turns.filter(item => item.id !== id)
  scene.value.nominal_tracks = scene.value.nominal_tracks.filter(item => item.id !== id)
  mapSelection.value = null
  turnId.value = 'new'
  dirty.value = true
  status.value = '未保存'
}

async function locate(id) {
  layout.value = 'split'
  await nextTick()
  focusRequest.value = { dataset: view.value.dataset, id }
}

function resizeSplit(event) {
  event.target.setPointerCapture(event.pointerId)
  const bounds = area.value.getBoundingClientRect()
  const move = event => { split.value = Math.max(35, Math.min(60, (event.clientY - bounds.top) / bounds.height * 100)) }
  const stop = () => {
    event.target.removeEventListener('pointermove', move)
    event.target.removeEventListener('pointerup', stop)
    event.target.removeEventListener('pointercancel', stop)
  }
  event.target.addEventListener('pointermove', move)
  event.target.addEventListener('pointerup', stop)
  event.target.addEventListener('pointercancel', stop)
}

function applyPath(procedureId, state) {
  const target = project.value.procedures.find(item => item.id === procedureId)
  target.paths[target.paths.findIndex(item => item.id === state.path.id)] = state.path
  for (const use of state.point_uses) {
    const index = target.point_uses.findIndex(item => item.id === use.id)
    if (index === -1) target.point_uses.push(use)
    else target.point_uses[index] = use
  }
  dirty.value = true
  status.value = '未保存'
}

async function save() {
  busy.value = true
  error.value = ''
  try {
    await request('/project/save', 'POST', {})
    dirty.value = false
    status.value = '已保存'
  } catch (failure) {
    error.value = failure.message
    status.value = '保存失败'
  } finally {
    busy.value = false
  }
}

function beforeUnload(event) {
  if (dirty.value || turnDrafts.value || spiralDrafts.value) {
    event.preventDefault()
    event.returnValue = ''
  }
}
onMounted(() => { load(); window.addEventListener('beforeunload', beforeUnload) })
onUnmounted(() => window.removeEventListener('beforeunload', beforeUnload))
</script>

<template>
  <div class="app-shell">
    <header class="app-header">
      <div class="brand"><svg viewBox="0 0 32 32" aria-hidden="true"><path d="M5 25L14 17L19 7L27 7M14 17L26 25" /><circle cx="5" cy="25" r="2" /><circle cx="19" cy="7" r="2" /></svg><span>飞行程序设计</span></div>
      <span v-if="project" class="project-name">{{ project.airport.icao }} <span>{{ project.airport.name }}</span></span>
      <div class="save-group"><span class="save-status" :class="{ dirty }" role="status">{{ status }}</span>
        <button class="primary" :disabled="!project || busy" @click="save">保存工程</button></div>
    </header>
    <div v-if="error" class="app-error" role="alert">{{ error }}
      <button v-if="!project" :disabled="busy" @click="load">重新载入</button>
      <button v-else class="icon-button" aria-label="关闭错误提示" @click="error = ''">×</button></div>
    <div v-if="project" class="app-body">
      <nav class="project-nav" aria-label="工程目录">
        <div class="nav-project"><strong>{{ project.airport.icao }}</strong><span>工程目录</span></div>
        <h2>基础数据</h2>
        <button v-for="(name, key) in datasetNames" :key="key" class="nav-item" :disabled="busy"
          :aria-current="!tool && view.kind === 'dataset' && view.dataset === key ? 'page' : undefined"
          @click="openDataset(key)"><span class="dataset-mark" aria-hidden="true">▤</span>{{ name }}<span class="count">{{ project.datasets[key].length }}</span></button>
        <h2>飞行程序</h2>
        <div v-for="item in project.procedures" :key="item.id" class="procedure-group">
          <h3>{{ item.name }}</h3>
          <button v-for="itemPath in item.paths" :key="itemPath.id" class="nav-item path-nav" :disabled="busy"
            :aria-current="!tool && view.kind === 'path' && view.procedureId === item.id && view.pathId === itemPath.id ? 'page' : undefined"
            @click="openPath(item.id, itemPath.id)"><span class="path-mark" aria-hidden="true"></span>{{ pathName(itemPath) }}</button>
        </div>
        <h2>工具</h2>
        <button class="nav-item" :disabled="busy" :aria-current="tool === 'performance' ? 'page' : undefined" @click="tool = 'performance'; cancelPick()">空速与转弯</button>
        <button class="nav-item" :disabled="busy" :aria-current="tool === 'nominal' && turnId === 'new' ? 'page' : undefined" @click="openTurn()">标称局部转弯</button>
        <button class="nav-item" :disabled="busy" :aria-current="tool === 'spiral' && spiralId === 'new' ? 'page' : undefined" @click="openSpiral()">单风螺旋</button>
        <template v-if="project.nominal_turns.length || project.wind_spirals.length">
          <h2>设计对象</h2>
          <button v-for="item in project.nominal_turns" :key="item.id" class="nav-item turn-nav" :disabled="busy"
            :aria-current="tool === 'nominal' && turnId === item.id ? 'page' : undefined" @click="openTurn(item.id)"><span aria-hidden="true">⌁</span>{{ item.inputs.name }}</button>
          <button v-for="item in project.wind_spirals" :key="item.id" class="nav-item turn-nav" :disabled="busy"
            :aria-current="tool === 'spiral' && spiralId === item.id ? 'page' : undefined" @click="openSpiral(item.id)"><span aria-hidden="true">◔</span>{{ item.inputs.name }}</button>
        </template>
      </nav>
      <main>
        <TurnPerformance v-show="tool === 'performance'" />
        <div v-show="!tool" class="layout-toolbar" aria-label="工作区布局">
          <button v-for="(name, mode) in { map: '图面', split: '图表', table: '表格' }" :key="mode"
            :aria-pressed="layout === mode" @click="layout = mode">{{ name }}</button>
        </div>
        <div v-show="tool !== 'performance'" ref="area" class="workspace-area" :class="geometricTool ? 'nominal' : layout" :style="{ '--split': `${split}%` }">
          <div v-show="geometricTool || layout !== 'table'" class="map-pane">
            <DesignMap v-if="scene" :scene="scene" :tracks="scene.nominal_tracks" :spirals="scene.wind_spirals" :picking="geometricTool && Boolean(activeEditor?.picking)" :selection="mapSelection" :focus-request="focusRequest" @select="selectOnMap" />
          </div>
          <div v-show="!tool && layout === 'split'" class="pane-divider" role="separator" tabindex="0" aria-label="调整图面与表格高度"
            aria-orientation="horizontal" :aria-valuenow="Math.round(split)" aria-valuemin="35" aria-valuemax="60"
            @pointerdown="resizeSplit" @keydown.up.prevent="split = Math.max(35, split - 5)" @keydown.down.prevent="split = Math.min(60, split + 5)"></div>
          <div v-show="!tool && layout !== 'map'" class="table-pane">
            <KeepAlive>
              <DatasetView v-if="view.kind === 'dataset'" :key="view.dataset" :kind="view.dataset"
                :records="project.datasets[view.dataset]" :selected="selected[view.dataset]"
                @select="selectRecord(view.dataset, $event)" @locate="locate" />
              <PathEditor v-else :key="`${procedure.id}/${path.id}`" :project="project" :procedure="procedure"
                :path="path" :busy="busy" @updated="applyPath" @busy="busy = $event" />
            </KeepAlive>
          </div>
          <NominalTurn v-show="tool === 'nominal'" ref="turnEditor" :project="project" :object-id="turnId" :busy="busy"
            @busy="busy = $event" @applied="applyTurn" @removed="removeTurn" @draft-change="turnDrafts = $event" />
          <SingleWindSpiral v-show="tool === 'spiral'" ref="spiralEditor" :project="project" :object-id="spiralId" :busy="busy"
            @busy="busy = $event" @applied="applySpiral" @removed="removeSpiral" @draft-change="spiralDrafts = $event" />
        </div>
      </main>
    </div>
  </div>
</template>
