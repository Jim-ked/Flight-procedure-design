<script setup>
import { computed, onActivated, ref, watch } from 'vue'
import { AgGridVue } from 'ag-grid-vue3'
import { AllCommunityModule, themeQuartz } from 'ag-grid-community'
import { request } from '../api'
import { tableRows, runwayPositionFields } from '../tableRecords'
import { pointChoiceColumn, pointChoices } from '../pointColumns'
const props = defineProps({ project: Object, chartId: String, busy: Boolean, scene: Object, sourceTableId: String })
const emit = defineEmits(['updated', 'busy', 'source', 'coordinates', 'table-selected'])
const references = ref([]), adding = ref(false), tableId = ref(''), scope = ref('all'), selected = ref([]), error = ref('')
const theme = themeQuartz.withParams({ fontFamily: '"Segoe UI", "Microsoft YaHei", sans-serif', fontSize: 13, rowHeight: 25, headerHeight: 28, spacing: 4, borderRadius: 0 })
const source = computed(() => adding.value ? props.project.tables.find(t => t.id === tableId.value) : references.value.find(t => t.table_id === tableId.value))
const rows = computed(() => tableRows(source.value?.records || [], source.value?.category === 'runways').map(r => ({ ...r, __id: r.__record_id,
  ...Object.fromEntries(['role', 'passing', 'reporting', 'annotation'].map(key => ['__' + key, r.__point?.[key] ?? ''])) })))
const columns = computed(() => {
  const fields = (source.value?.fields || []).filter(f => source.value?.category !== 'runways' || runwayPositionFields.includes(f.name))
    .map(f => ({ field: f.name, headerName: f.alias + (f.unit ? ` (${f.unit})` : ''), width: 140, editable: false }))
  if (source.value?.category === 'runways') fields.push({ field: '__uses', headerName: '方向与用途', width: 340 })
  if (!adding.value) fields.push(...[0, 1].map((axis) => ({ colId: axis === 0 ? '__x' : '__y', headerName: axis === 0 ? 'X / E (m)' : 'Y / N (m)', width: 145,
    valueGetter: p => p.data.__xy?.[axis], valueFormatter: p => p.value == null ? '' : p.value.toFixed(3) })))
  if (!adding.value && ['fixes', 'navaids'].includes(source.value?.category)) {
    const local = [pointChoiceColumn('__passing', 'passing', '通过方式'), pointChoiceColumn('__reporting', 'reporting', '报告要求'),
      { field: '__role', headerName: '本图角色', width: 105 }, { field: '__annotation', headerName: '本图注记', width: 180 }]
      .map(column => ({ ...column, editable: () => !props.busy }))
    const nameIndex = fields.findIndex(f => f.field === 'name')
    fields.splice(nameIndex + 1, 0, ...local)
  }
  return fields
})
async function load() { references.value = (await request(`/charts/${props.chartId}/scene`)).tables; if (!adding.value && !references.value.some(t => t.table_id === tableId.value)) tableId.value = references.value[0]?.table_id || '' }
watch(() => props.sourceTableId, value => { if (value) tableId.value = value }, { immediate: true })
watch(tableId, value => { if (!adding.value) emit('table-selected', value) })
watch(() => props.scene, async () => { try { await load() } catch (failure) { error.value = failure.message } })
onActivated(async () => { try { await load(); if (references.value.some(t => t.table_id === props.sourceTableId)) tableId.value = props.sourceTableId } catch (failure) { error.value = failure.message } })
async function run(action) {
  emit('busy', true); error.value = ''
  try { await action(); adding.value = false; await load(); selected.value = []; emit('updated') }
  catch (failure) { error.value = failure.message }
  finally { emit('busy', false) }
}
function add() { return run(() => request(`/charts/${props.chartId}/data`, 'POST', { table_id: tableId.value, record_ids: scope.value === 'all' ? null : rows.value.filter(r => selected.value.includes(r.__id)).flatMap(r => r.__ids) })) }
function edit(event) {
  const key = event.colDef.field.slice(2)
  const value = pointChoices[key] ? event.newValue || null : event.newValue ?? ''
  return run(() => request(`/charts/${props.chartId}/data/points/${event.data.__point.id}`, 'PATCH', { [key]: value }))
}
</script>
<template>
  <section class="workspace-view" aria-label="航图数据引用">
    <div class="attribute-tools">
      <template v-if="adding">
        <select v-model="tableId" aria-label="项目数据表" @change="selected = []"><option value="" disabled>选择项目表</option><option v-for="table in project.tables" :key="table.id" :value="table.id">{{ table.name }}</option></select>
        <select v-model="scope" aria-label="引用范围"><option value="all">整表引用</option><option value="selected">仅所选记录</option></select>
        <button :disabled="busy || !source || (scope === 'selected' && !selected.length)" @click="add">加入本图</button><button @click="adding = false; tableId = references[0]?.table_id || ''">取消</button>
      </template>
      <template v-else>
        <button :disabled="busy || !project.tables.length" @click="adding = true; tableId = ''; selected = []">从项目引用…</button>
        <select v-model="tableId" aria-label="本图数据表" @change="selected = []"><option v-for="table in references" :key="table.table_id" :value="table.table_id">{{ table.name }}</option></select>
        <button :disabled="busy || !source" @click="run(() => request(`/charts/${chartId}/data/${tableId}`, 'DELETE'))">移除引用</button>
        <button :disabled="busy || !selected.length" title="剩余数据改为指定记录引用" @click="run(() => request(`/charts/${chartId}/data/${tableId}/remove-records`, 'POST', rows.filter(r => selected.includes(r.__id)).flatMap(r => r.__ids)))">移除所选</button>
        <button :disabled="!source" @click="$emit('source', tableId)">打开项目表</button>
        <button @click="$emit('coordinates')">坐标设置</button>
        <span v-if="source">{{ source.mode === 'all' ? '整表引用' : '指定记录' }} · {{ rows.length }} 条</span>
      </template>
    </div>
    <p v-if="error" role="alert" class="error-message">{{ error }}</p>
    <AgGridVue v-if="source" :key="tableId + adding" class="attribute-grid" :modules="[AllCommunityModule]" :theme="theme" :column-defs="columns" :row-data="rows" :get-row-id="p => p.data.__id"
      :default-col-def="{ resizable: true, sortable: true }" :row-selection="{ mode: 'multiRow' }" :read-only-edit="true" :single-click-edit="true" :stop-editing-when-cells-lose-focus="true"
      @selection-changed="selected = $event.api.getSelectedRows().map(r => r.__id)"
      @cell-edit-request="edit" />
  </section>
</template>
<style scoped>
.attribute-tools { flex-wrap:wrap; } select { max-width:240px; min-width:90px; } .error-message { padding:4px 8px; margin:0; }
</style>
