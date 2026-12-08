<script setup>
import { computed, ref } from 'vue'
import DataTable from './DataTable.vue'
import EditPointUseDialog from './EditPointUseDialog.vue'
import { request } from '../api'
import { positionLabel, roles, passingNames, reportingNames, altitudeText, pathName } from '../display'
const props = defineProps({ project: Object, procedure: Object, selected: String, busy: Boolean })
const emit = defineEmits(['select', 'locate', 'updated', 'busy'])
const editing = ref(null), error = ref('')
const rows = computed(() => props.procedure.point_uses.map(use => ({
  id: use.id, name: positionLabel(props.project, use.position_ref), role: roles[use.role] ?? use.role,
  passing: passingNames[use.passing] ?? '—', altitude: altitudeText(use.constraints.altitude), speed: use.constraints.max_ias_kt,
  reporting: reportingNames[use.reporting] ?? '—', annotation: use.annotation,
  paths: props.procedure.paths.filter(path => path.occurrences.some(item => item.anchor.point_use_id === use.id)).map(pathName).join('、') || '未用于路径',
})))
const columns = [{ key: 'name', label: '点名' }, { key: 'role', label: '角色' }, { key: 'passing', label: '通过方式' },
  { key: 'reporting', label: '报告要求' }, { key: 'altitude', label: '高度约束 (m)' },
  { key: 'speed', label: '最大 IAS (kt)' }, { key: 'annotation', label: '注记' }, { key: 'paths', label: '引用路径' }]
async function save(body) {
  error.value = ''; emit('busy', true)
  try {
    const state = await request(`/procedures/${encodeURIComponent(props.procedure.id)}/point-uses/${encodeURIComponent(editing.value.id)}`, 'PUT', body)
    emit('updated', props.procedure.id, state)
    editing.value = null
  } catch (failure) { error.value = failure.message }
  finally { emit('busy', false) }
}
</script>
<template>
  <section class="workspace-view" aria-label="程序用点表">
    <div class="toolbar">
      <button :disabled="busy || !selected" @click="error = ''; editing = procedure.point_uses.find(use => use.id === selected)">修改</button>
      <button :disabled="!selected" @click="$emit('locate', selected)">图面定位</button><span class="muted">{{ rows.length }} 项</span></div>
    <DataTable :columns="columns" :rows="rows" :selected="selected" @select="$emit('select', $event)" />
    <EditPointUseDialog v-if="editing" :project="project" :procedure="procedure" :use="editing" :busy="busy" :error="error"
      @save="save" @close="editing = null" />
  </section>
</template>
