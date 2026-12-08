<script setup>
import { computed } from 'vue'
import DataTable from './DataTable.vue'
import { positionLabel, roles, passingNames, altitudeText } from '../display'
const props = defineProps({ project: Object, procedure: Object, selected: String })
defineEmits(['select', 'locate'])
const rows = computed(() => props.procedure.point_uses.map(use => ({
  id: use.id, name: positionLabel(props.project, use.position_ref), role: roles[use.role] ?? use.role,
  passing: passingNames[use.passing] ?? '—', altitude: altitudeText(use.constraints.altitude), speed: use.constraints.max_ias_kt,
})))
const columns = [{ key: 'name', label: '点名' }, { key: 'role', label: '角色' }, { key: 'passing', label: '通过方式' },
  { key: 'altitude', label: '高度约束 (m)' }, { key: 'speed', label: '最大 IAS (kt)' }]
</script>
<template>
  <section class="workspace-view" aria-label="程序用点表">
    <div class="toolbar"><button :disabled="!selected" @click="$emit('locate', selected)">图面定位</button><span class="muted">{{ rows.length }} 项</span></div>
    <DataTable :columns="columns" :rows="rows" :selected="selected" @select="$emit('select', $event)" />
  </section>
</template>
