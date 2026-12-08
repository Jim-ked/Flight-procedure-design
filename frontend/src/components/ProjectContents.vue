<script setup>
import { datasetNames, pathName } from '../display'
import UiIcon from './UiIcon.vue'
defineProps({ project: Object, activeId: String, busy: Boolean })
defineEmits(['dataset', 'view', 'path', 'object'])
const objects = (project, owner) => [
  ...project.nominal_turns.filter(item => item.procedure_id === owner).map(item => ({ ...item, kind: 'nominal' })),
  ...project.wind_spirals.filter(item => item.procedure_id === owner).map(item => ({ ...item, kind: 'spiral' })),
]
</script>
<template>
  <nav class="project-contents" aria-label="工程目录">
    <button class="tree-row tree-title" :aria-current="activeId === 'project' ? 'page' : undefined" @click="$emit('view', 'project')"><UiIcon name="folder" />{{ project.airport.icao }} · 工程总览</button>
    <details open><summary><UiIcon name="folder" />基础数据</summary>
      <button v-for="(name, key) in datasetNames" :key="key" class="tree-row" @click="$emit('dataset', key)"><UiIcon name="table" />{{ name }}<span class="count">{{ project.datasets[key].length }}</span></button>
    </details>
    <details open><summary><UiIcon name="folder" />飞行程序</summary>
      <details v-for="procedure in project.procedures" :key="procedure.id" open class="tree-nested">
        <summary><button :aria-current="activeId === procedure.id ? 'page' : undefined" @click.stop.prevent="$emit('view', procedure.id)">{{ procedure.name }}</button></summary>
        <button class="tree-row" @click="$emit('dataset', 'procedure_points', procedure.id)"><UiIcon name="point" />程序用点</button>
        <button v-for="path in procedure.paths" :key="path.id" class="tree-row" @click="$emit('path', procedure.id, path.id)"><UiIcon name="curve" />{{ pathName(path) }}</button>
        <button v-for="item in objects(project, procedure.id)" :key="item.id" class="tree-row" :disabled="busy" @click="$emit('object', item.kind, item.id)"><UiIcon name="curve" />{{ item.inputs.name }}</button>
      </details>
    </details>
    <details v-if="objects(project, null).length" open><summary><UiIcon name="folder" />工程构造</summary>
      <button v-for="item in objects(project, null)" :key="item.id" class="tree-row" :disabled="busy" @click="$emit('object', item.kind, item.id)"><UiIcon name="curve" />{{ item.inputs.name }}</button>
    </details>
  </nav>
</template>
