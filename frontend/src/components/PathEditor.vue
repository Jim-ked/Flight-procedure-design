<script setup>
import { computed, ref } from 'vue'
import { pathUrl, request } from '../api'
import { occurrenceRow, pathName } from '../display'
import DataTable from './DataTable.vue'
import AddOccurrenceDialog from './AddOccurrenceDialog.vue'

const props = defineProps({ project: Object, procedure: Object, path: Object, busy: Boolean })
const emit = defineEmits(['updated', 'busy', 'select', 'point-use'])
const selectedId = ref(null)
const adding = ref(false)
const error = ref('')
const rows = computed(() => props.path.occurrences.map((item, index) => occurrenceRow(props.project, props.procedure, item, index)))
const selectedIndex = computed(() => rows.value.findIndex(row => row.id === selectedId.value))
const selected = computed(() => rows.value[selectedIndex.value])
const selectedUseId = computed(() => props.path.occurrences[selectedIndex.value]?.anchor.point_use_id)
const columns = [
  { key: 'order', label: '序号', numeric: true }, { key: 'name', label: '点位 / 条件' },
  { key: 'role', label: '角色' }, { key: 'altitude', label: '高度 (m)' },
  { key: 'speed', label: '最大 IAS (kt)', numeric: true }, { key: 'passing', label: '通过方式' },
  { key: 'reporting', label: '报告要求' },
]

async function edit(method, suffix, body) {
  emit('busy', true)
  error.value = ''
  try {
    const state = await request(pathUrl(props.procedure.id, props.path.id) + suffix, method, body)
    emit('updated', props.procedure.id, state)
    return state
  } catch (failure) {
    error.value = failure.message
  } finally {
    emit('busy', false)
  }
}

async function add(body) {
  const previous = new Set(props.path.occurrences.map(item => item.id))
  const state = await edit('POST', '/occurrences', body)
  if (state) {
    selectedId.value = state.path.occurrences.find(item => !previous.has(item.id)).id
    adding.value = false
  }
}

function move(offset) {
  const ids = props.path.occurrences.map(item => item.id)
  const from = selectedIndex.value, to = from + offset
  const [moved] = ids.splice(from, 1)
  ids.splice(to, 0, moved)
  edit('PATCH', '', { occurrence_ids: ids })
}

function select(id) {
  selectedId.value = id
  const occurrence = props.path.occurrences.find(item => item.id === id)
  if (occurrence.anchor.kind === 'point_use') emit('select', occurrence.anchor.point_use_id)
}

async function remove() {
  const index = selectedIndex.value
  const state = await edit('DELETE', `/occurrences/${encodeURIComponent(selectedId.value)}`)
  if (state) selectedId.value = state.path.occurrences[Math.min(index, state.path.occurrences.length - 1)]?.id ?? null
}
</script>

<template>
  <section class="workspace-view">
    <header class="view-heading"><div><p class="eyebrow">{{ procedure.name }}</p><h1>{{ pathName(path) }}</h1></div>
      <span class="tag">{{ { main: '主路径', transition: '过渡路径', missed_approach: '复飞路径' }[path.purpose] }}</span></header>
    <div class="toolbar path-toolbar">
      <button class="primary" :disabled="busy" @click="error = ''; adding = true">＋ 添加路径项</button>
      <span class="toolbar-divider"></span>
      <button :disabled="busy || selectedIndex <= 0" @click="move(-1)">上移</button>
      <button :disabled="busy || selectedIndex < 0 || selectedIndex === rows.length - 1" @click="move(1)">下移</button>
      <button class="danger-text" :disabled="busy || !selected" @click="remove">移除引用</button>
      <button :disabled="!selectedUseId" @click="$emit('point-use', selectedUseId)">查看用点</button>
      <span class="toolbar-end muted">{{ rows.length }} 项</span>
    </div>
    <p v-if="error && !adding" class="error-message" role="alert">{{ error }}</p>
    <DataTable :columns="columns" :rows="rows" :selected="selectedId" @select="select" />
    <footer class="view-footer">{{ selected ? `已选：第 ${selected.order} 项 ${selected.name}` : '未选择' }}</footer>
    <AddOccurrenceDialog v-if="adding" :project="project" :procedure="procedure" :selected="selected"
      :busy="busy" :error="error" @close="adding = false; error = ''" @add="add" />
  </section>
</template>
