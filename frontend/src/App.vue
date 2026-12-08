<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { request } from './api'
import { datasetNames, pathName } from './display'
import DatasetView from './components/DatasetView.vue'
import PathEditor from './components/PathEditor.vue'

const project = ref(null)
const view = ref({ kind: 'dataset', dataset: 'fixes' })
const busy = ref(false)
const dirty = ref(false)
const status = ref('正在载入…')
const error = ref('')
const procedure = computed(() => project.value?.procedures.find(item => item.id === view.value.procedureId))
const path = computed(() => procedure.value?.paths.find(item => item.id === view.value.pathId))

async function load() {
  error.value = ''
  busy.value = true
  try {
    project.value = await request('/project')
    status.value = '已载入'
  } catch (failure) {
    error.value = failure.message
    status.value = '载入失败'
  } finally {
    busy.value = false
  }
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
  if (dirty.value) {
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
          :aria-current="view.kind === 'dataset' && view.dataset === key ? 'page' : undefined"
          @click="view = { kind: 'dataset', dataset: key }"><span class="dataset-mark" aria-hidden="true">▤</span>{{ name }}<span class="count">{{ project.datasets[key].length }}</span></button>
        <h2>飞行程序</h2>
        <div v-for="item in project.procedures" :key="item.id" class="procedure-group">
          <h3>{{ item.name }}</h3>
          <button v-for="itemPath in item.paths" :key="itemPath.id" class="nav-item path-nav" :disabled="busy"
            :aria-current="view.kind === 'path' && view.procedureId === item.id && view.pathId === itemPath.id ? 'page' : undefined"
            @click="view = { kind: 'path', procedureId: item.id, pathId: itemPath.id }"><span class="path-mark" aria-hidden="true"></span>{{ pathName(itemPath) }}</button>
        </div>
      </nav>
      <main>
        <KeepAlive>
          <DatasetView v-if="view.kind === 'dataset'" :key="view.dataset" :kind="view.dataset" :records="project.datasets[view.dataset]" />
          <PathEditor v-else :key="`${procedure.id}/${path.id}`" :project="project" :procedure="procedure" :path="path"
            :busy="busy" @updated="applyPath" @busy="busy = $event" />
        </KeepAlive>
      </main>
    </div>
  </div>
</template>
