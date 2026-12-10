<script setup>
import { computed, onMounted, ref, shallowRef, watch } from 'vue'
import { AgGridVue } from 'ag-grid-vue3'
import { AllCommunityModule, themeQuartz } from 'ag-grid-community'
import { request } from '../api'
import TableFields from './TableFields.vue'
import { tableRows, runwayPositionFields as positionFields } from '../tableRecords'
const props = defineProps({ table: Object, busy: Boolean, showFields: Boolean })
const emit = defineEmits(['updated', 'busy', 'draft-change', 'append'])
const grid = shallowRef(null), mode = ref('records'), query = ref(''), selected = ref([]), error = ref('')
const protectedNames = ref([]), batchField = ref(''), batchValue = ref(''), draft = ref(null), fieldsDirty = ref(false)
const theme = themeQuartz.withParams({ fontFamily: '"Segoe UI", "Microsoft YaHei", sans-serif', fontSize: 13, rowHeight: 25, headerHeight: 28, spacing: 4, borderRadius: 0, wrapperBorderRadius: 0 })
const runwayPositions = ref(true)
const groupedRunways = computed(() => props.table.category === 'runways' && runwayPositions.value)

const columns = computed(() => props.table.fields.filter(f => !groupedRunways.value || positionFields.includes(f.name)).map(field => ({ field: field.name, headerName: field.alias + (field.unit ? ` (${field.unit})` : ''), width: field.type === 'text' ? 140 : 132,
  cellDataType: false, cellEditor: 'agTextCellEditor', editable: () => !props.busy,
  valueFormatter: p => p.value == null ? '' : typeof p.value === 'number' && field.decimals != null ? p.value.toFixed(field.decimals) : String(p.value),
})).concat(groupedRunways.value ? [{ field: '__uses', headerName: '方向与用途', width: 340, editable: false }] : []))
const rows = computed(() => tableRows(props.table.records, groupedRunways.value))
watch(() => props.showFields, value => { if (value) mode.value = 'fields' }, { immediate: true })
watch([draft, fieldsDirty], () => emit('draft-change', Boolean(draft.value || fieldsDirty.value)))
onMounted(async () => { try { protectedNames.value = (await request(`/project/tables/schema/${props.table.category}`)).map(f => f.name) } catch (failure) { error.value = failure.message } })
async function apply(action) {
  emit('busy', true); error.value = ''
  try { const table = await action(); emit('updated', table); return true }
  catch (failure) { error.value = failure.message; grid.value?.refreshCells({ force: true }); return false }
  finally { emit('busy', false) }
}
function edit(edits) { return apply(() => request(`/project/tables/${props.table.id}/records`, 'PATCH', edits)) }
function assign() { return edit(selected.value.map(id => ({ record_id: id, field: batchField.value, value: batchValue.value }))) }
async function saveFields({ fields, renames, deleted }) {
  const affected = deleted.map(name => ({ name, count: props.table.records.filter(r => r.values[name] != null).length })).filter(f => f.count)
  if (affected.length && !window.confirm('删除字段将清除已有值：' + affected.map(f => `${f.name}（${f.count} 条）`).join('、'))) return
  if (await apply(() => request(`/project/tables/${props.table.id}/fields`, 'PUT', { fields, renames, confirm_delete: affected.length > 0 }))) {
    fieldsDirty.value = false; mode.value = 'records'; batchField.value = ''
  }
}
async function removeRows() {
  if (!window.confirm(`删除所选 ${selected.value.length} 条项目记录？`)) return
  const ids = groupedRunways.value ? rows.value.filter(r => selected.value.includes(r.__record_id)).flatMap(r => r.__ids) : selected.value
  if (await apply(() => request(`/project/tables/${props.table.id}/remove-records`, 'POST', ids))) selected.value = []
}
function newRow() { draft.value = Object.fromEntries(props.table.fields.map(f => [f.name, ''])) }
async function saveRow() {
  if (await apply(() => request(`/project/tables/${props.table.id}/records`, 'POST', { values: draft.value }))) draft.value = null
}
function paste(event) {
  if (!grid.value || props.busy || mode.value !== 'records') return
  const content = event.clipboardData.getData('text/plain')
  if (event.target.matches('input, textarea') && !/[\t\r\n]/.test(content)) return
  const cell = grid.value.getFocusedCell()
  if (!cell) return
  const fields = grid.value.getAllDisplayedColumns().map(c => c.getColId()).filter(id => props.table.fields.some(f => f.name === id))
  const start = fields.indexOf(cell.column.getColId())
  if (start < 0) return
  event.preventDefault()
  const matrix = content.replace(/\r\n/g, '\n').replace(/\n$/, '').split('\n').map(line => line.split('\t'))
  const edits = []
  for (let r = 0; r < matrix.length; r++) {
    const row = grid.value.getDisplayedRowAtIndex(cell.rowIndex + r)
    if (!row || start + matrix[r].length > fields.length) { error.value = '粘贴区域超出当前表的记录或字段范围'; return }
    for (let c = 0; c < matrix[r].length; c++) edits.push({ record_id: row.data.__record_id, field: fields[start + c], value: matrix[r][c] })
  }
  edit(edits)
}
</script>
<template>
  <section class="workspace-view" aria-label="项目属性表" @paste.capture="paste">
    <div class="attribute-tools">
      <button :aria-pressed="mode === 'records'" :disabled="fieldsDirty" @click="mode = 'records'">属性表</button>
      <button v-if="table.category === 'runways'" @click="runwayPositions = !runwayPositions; selected = []; grid?.deselectAll()">{{ runwayPositions ? '位置用途' : '按位置显示' }}</button>
      <button :aria-pressed="mode === 'fields'" :disabled="!!draft" @click="mode = 'fields'">字段</button>
      <template v-if="mode === 'records'">
        <button :disabled="busy || !!draft" @click="newRow">新增记录</button><button :disabled="busy || !selected.length" @click="removeRows">删除记录</button>
        <button :disabled="busy || !!draft" @click="$emit('append', table)">追加…</button>
        <input v-model="query" type="search" aria-label="搜索当前表" placeholder="查找" /><span>{{ groupedRunways ? rows.length + ' 个位置 · ' + table.records.length + ' 项用途' : table.records.length + ' 条' }} · 已选 {{ selected.length }}</span>
      </template>
    </div>
    <p v-if="error" role="alert" class="error-message table-error">{{ error }}</p>
    <TableFields v-if="mode === 'fields'" :fields="table.fields" :protected-names="protectedNames" :busy="busy" @change="fieldsDirty = true" @cancel="fieldsDirty = false; mode = 'records'" @save="saveFields" />
    <template v-else>
      <form v-if="selected.length && !draft" class="attribute-tools" @submit.prevent="assign">
        <select v-model="batchField" required aria-label="批量字段"><option disabled value="">选择字段</option><option v-for="field in table.fields.filter(f => !groupedRunways || positionFields.includes(f.name))" :key="field.name" :value="field.name">{{ field.alias }}</option></select>
        <input v-model="batchValue" aria-label="批量值" /><button :disabled="busy || !batchField">应用到所选 {{ selected.length }} 条</button>
      </form>
      <form v-if="draft" class="new-row" @submit.prevent="saveRow">
        <div><label v-for="field in table.fields" :key="field.name">{{ field.alias }}{{ field.nullable ? '' : ' *' }}<input v-model="draft[field.name]" :aria-label="'新增 ' + field.alias" :required="!field.nullable" /></label></div>
        <footer><button type="button" @click="draft = null">取消</button><button class="primary" :disabled="busy">添加记录</button></footer>
      </form>
      <AgGridVue v-else class="attribute-grid" :modules="[AllCommunityModule]" :theme="theme" :column-defs="columns" :row-data="rows" :get-row-id="p => p.data.__record_id"
        :default-col-def="{ resizable: true, sortable: true }" :row-selection="{ mode: 'multiRow', enableClickSelection: false }" :selection-column-def="{ pinned: 'left', width: 34, minWidth: 34 }"
        :quick-filter-text="query" :read-only-edit="true" :stop-editing-when-cells-lose-focus="true"
        @grid-ready="grid = $event.api" @selection-changed="selected = $event.api.getSelectedRows().map(r => r.__record_id)"
        @cell-edit-request="edit([{ record_id: $event.data.__record_id, field: $event.colDef.field, value: $event.newValue }])" />
    </template>
  </section>
</template>
<style scoped>
.attribute-tools { flex-wrap:wrap; } .attribute-tools input { width:125px; min-width:0; } .attribute-tools select { max-width:160px; }
.table-error { margin:0; padding:4px 8px; max-height:72px; overflow:auto; flex-shrink:0; }
.new-row { display:flex; flex:1; min-height:0; flex-direction:column; }
.new-row > div { display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:8px; padding:8px; overflow:auto; }
.new-row label { display:grid; gap:3px; } .new-row input { min-width:0; width:100%; box-sizing:border-box; }
.new-row footer { display:flex; justify-content:flex-end; padding:6px; gap:6px; margin-top:auto; }
</style>
