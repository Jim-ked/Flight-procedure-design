<script setup>
import { computed, ref, shallowRef } from 'vue'
import { AgGridVue } from 'ag-grid-vue3'
import { AllCommunityModule, themeQuartz } from 'ag-grid-community'
import { request } from '../api'
const props = defineProps({ project: Object, chartId: String, rows: Array, busy: Boolean })
const emit = defineEmits(['updated', 'busy', 'select', 'locate', 'edit-tp'])
const grid = shallowRef(null), adding = ref(false), selected = ref([]), query = ref(''), error = ref('')
const field = ref('role'), value = ref('')
const relation = ref('')
const relations = { at: '等于', at_or_above: '不低于', at_or_below: '不高于', unknown: '关系未定' }
const selectedTP = computed(() => selected.value.length === 1 && props.rows.find(r => r.point.id === selected.value[0])?.point.position_ref.kind === 'departure_tp')
const theme = themeQuartz.withParams({ fontFamily: '"Segoe UI", "Microsoft YaHei", sans-serif', fontSize: 13, rowHeight: 25, headerHeight: 28, spacing: 4, borderRadius: 0, wrapperBorderRadius: 0 })
const choices = { passing: { '': '未指定', fly_by: '旁切', fly_over: '飞越' }, reporting: { '': '未指定', compulsory: '强制报告', on_request: '按要求报告' } }
const columns = computed(() => adding.value ? [{ field: 'label', headerName: '点名', flex: 1 }, { field: 'kind', headerName: '类型', width: 90 }] : [
  { field: 'label', headerName: '点名', pinned: 'left', width: 170 },
  { field: 'x', headerName: 'X / E (m)', width: 125, valueFormatter: p => p.value.toFixed(2) },
  { field: 'y', headerName: 'Y / N (m)', width: 135, valueFormatter: p => p.value.toFixed(2) },
  ...['role', 'passing', 'reporting', 'annotation'].map((key, index) => ({ field: key, headerName: ['角色', '通过方式', '报告要求', '注记'][index], width: index === 3 ? 160 : 105, editable: () => !props.busy,
    ...(choices[key] ? { cellEditor: 'agSelectCellEditor', cellEditorParams: { values: Object.keys(choices[key]) }, valueFormatter: p => choices[key][p.value] } : {}) })),
  { field: 'altitude', headerName: '高度约束 (m)', width: 150, valueFormatter: p => p.value ? `${relations[p.value.relation]} ${p.value.value_m}` : '' },
  { field: 'max_ias_kt', headerName: '最大 IAS (kt)', width: 135, editable: () => !props.busy, cellDataType: 'number' },
])
const data = computed(() => adding.value ? [
  ...props.project.datasets.fixes.map(p => ({ id: 'fix:' + p.id, label: p.label, kind: '定位点', reference: { kind: 'fix', id: p.id } })),
  ...props.project.datasets.navaids.map(p => ({ id: 'navaid:' + p.id, label: p.ident || p.name, kind: '导航台', reference: { kind: 'navaid', id: p.id } })),
] : props.rows.map(row => ({ id: row.point.id, label: row.label, x: row.xy[0], y: row.xy[1], ...row.point.constraints, ...Object.fromEntries(['role', 'passing', 'reporting', 'annotation'].map(k => [k, row.point[k] ?? ''])) })))
function mode(add) { adding.value = add; selected.value = []; query.value = ''; error.value = ''; grid.value.deselectAll() }
async function run(action) {
  emit('busy', true); error.value = ''
  try { await action(); emit('updated'); if (adding.value) mode(false) }
  catch (failure) { error.value = failure.message; grid.value.refreshCells({ force: true }) }
  finally { emit('busy', false) }
}
function patch(ids, key, input) {
  let changes
  if (key === 'altitude') {
    if (input !== '' && !relation.value) { error.value = '请选择高度关系'; return }
    changes = { constraints: { altitude: input === '' ? null : { value_m: Number(input), relation: relation.value } } }
  } else if (key === 'max_ias_kt') changes = { constraints: { max_ias_kt: input === '' || input === null ? null : Number(input) } }
  else changes = { [key]: choices[key] && input === '' ? null : input }
  return run(() => request(`/charts/${props.chartId}/points`, 'PATCH', { point_ids: ids, changes }))
}
function adopt() { return run(() => request(`/charts/${props.chartId}/points/adopt`, 'POST', { position_refs: grid.value.getSelectedRows().map(r => r.reference) })) }
function editAltitude(event) {
  if (event.colDef.field !== 'altitude' || props.busy) return
  grid.value.deselectAll(); event.node.setSelected(true)
  field.value = 'altitude'; value.value = event.data.altitude?.value_m ?? ''; relation.value = event.data.altitude?.relation ?? ''
}
function remove() {
  const id = selected.value[0]
  return run(async () => { await request(`/charts/${props.chartId}/points/${id}`, 'DELETE'); selected.value = []; emit('select', []) })
}
</script>
<template>
  <section class="workspace-view" aria-label="本图用点表">
    <div class="attribute-tools">
      <template v-if="adding"><button :disabled="busy || !selected.length" @click="adopt">加入本图</button><button :disabled="busy" @click="mode(false)">取消</button></template>
      <template v-else><button :disabled="busy" @click="mode(true)">从项目选入</button><button :disabled="!selected.length" @click="$emit('locate', selected)">定位</button><button v-if="selectedTP" :disabled="busy" @click="$emit('edit-tp', selected[0])">编辑 TP</button><button :disabled="busy || selected.length !== 1" @click="remove">移除用点</button></template>
      <input v-model="query" type="search" aria-label="搜索本图用点" placeholder="查找" />
      <span>{{ data.length }} 条</span>
    </div>
    <form v-if="!adding && selected.length" class="attribute-tools" @submit.prevent="patch(selected, field, value)">
      <span>所选 {{ selected.length }} 项</span>
      <select v-model="field" aria-label="批量字段" @change="value = ''; relation = ''"><option value="role">角色</option><option value="passing">通过方式</option><option value="reporting">报告要求</option><option value="annotation">注记</option><option value="altitude">高度约束 (m)</option><option value="max_ias_kt">最大 IAS (kt)</option></select>
      <select v-if="field === 'altitude'" v-model="relation" aria-label="高度关系"><option disabled value="">选择关系</option><option v-for="(label, key) in relations" :key="key" :value="key">{{ label }}</option></select>
      <select v-if="choices[field]" v-model="value" aria-label="批量值"><option v-for="(label, key) in choices[field]" :key="key" :value="key">{{ label }}</option></select>
      <input v-else v-model="value" aria-label="批量值" :type="['altitude', 'max_ias_kt'].includes(field) ? 'number' : 'text'" step="any" />
      <button type="submit" :disabled="busy">应用到所选</button>
    </form>
    <p v-if="error" role="alert" class="error-message">{{ error }}</p>
    <AgGridVue class="attribute-grid" :modules="[AllCommunityModule]" :theme="theme" :column-defs="columns" :row-data="data" :get-row-id="p => p.data.id"
      :default-col-def="{ resizable: true, sortable: true }" :row-selection="{ mode: 'multiRow', enableClickSelection: false }" :selection-column-def="{ pinned: 'left', width: 34, minWidth: 34 }"
      :quick-filter-text="query" :read-only-edit="true" :stop-editing-when-cells-lose-focus="true"
      @grid-ready="grid = $event.api" @selection-changed="selected = $event.api.getSelectedRows().map(r => r.id); !adding && $emit('select', selected)"
      @cell-double-clicked="editAltitude" @cell-edit-request="patch([$event.data.id], $event.colDef.field, $event.newValue)" />
  </section>
</template>
<style scoped>
.attribute-tools { flex-wrap: wrap; }
.attribute-tools input { width: 100px; min-width: 0; }
.attribute-tools select { max-width: 135px; }
</style>
