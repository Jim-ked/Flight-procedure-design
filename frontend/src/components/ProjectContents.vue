<script setup>
import { datasetNames, pathName } from '../display'
import UiIcon from './UiIcon.vue'
defineProps({ project: Object, activeId: String, section: String })
defineEmits(['dataset', 'view', 'path'])
</script>
<template>
  <nav class="project-contents" :aria-label="section === 'data' ? '数据目录' : '程序目录'">
    <button v-if="section === 'data'" class="tree-row tree-title" :aria-current="activeId === 'project' ? 'page' : undefined" @click="$emit('view', 'project')"><UiIcon name="folder" />{{ project.airport.icao }} · 工程总览</button>
    <div v-if="section === 'data'" class="project-datasets">
      <button v-for="(name, key) in datasetNames" :key="key" class="tree-row" @click="$emit('dataset', key)"><UiIcon name="table" />{{ name }}<span class="count">{{ project.datasets[key].length }}</span></button>
    </div>
    <div v-if="section === 'procedure'">
      <details v-for="procedure in project.procedures" :key="procedure.id" open class="tree-nested">
        <summary><button :aria-current="activeId === procedure.id ? 'page' : undefined" @click.stop.prevent="$emit('view', procedure.id)">{{ procedure.name }}</button></summary>
        <button class="tree-row" @click="$emit('dataset', 'procedure_points', procedure.id)"><UiIcon name="point" />程序用点</button>
        <button v-for="path in procedure.paths" :key="path.id" class="tree-row" @click="$emit('path', procedure.id, path.id)"><UiIcon name="curve" />{{ pathName(path) }}</button>
      </details>
    </div>
  </nav>
</template>
