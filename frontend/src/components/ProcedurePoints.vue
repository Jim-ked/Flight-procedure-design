<script setup>
import { computed, nextTick, ref, shallowRef, watch } from 'vue'
import { AgGridVue } from 'ag-grid-vue3'
import { AllCommunityModule, themeQuartz } from 'ag-grid-community'
import UiIcon from './UiIcon.vue'
import { positionLabel, roles, passingNames, reportingNames, altitudeText, pathName } from '../display'

const props = defineProps({ project: Object, procedure: Object, picking: Boolean, selected: { type: Array, default: () => [] } })
const emit = defineEmits(['select', 'locate', 'properties'])
const grid = shallowRef(null), query = ref(''), searching = ref(false), searchInput = ref(null)
const onlySelected = ref(false), visibleCount = ref(0), fieldsOpen = ref(false), columnState = ref([])
const theme = themeQuartz.withParams({ fontFamily: '"Segoe UI", "Microsoft YaHei", sans-serif', fontSize: 13,
  headerFontSize: 13, rowHeight: 25, headerHeight: 28, spacing: 4, cellHorizontalPadding: 8,
  borderRadius: 0, wrapperBorderRadius: 0, borderColor: '#cbd1d9', headerBackgroundColor: '#eef1f5',
  selectedRowBackgroundColor: '#deedfc', rowHoverColor: '#f0f6fc', accentColor: '#0078d4',
  columnBorder: true, rowBorder: true, wrapperBorder: false })
const columns = [
  { field: 'name', headerName: '点名', width: 100, pinned: 'left' },
  { field: 'role', headerName: '角色', width: 88 },
  { field: 'passing', headerName: '通过方式', width: 88 },
  { field: 'reporting', headerName: '报告要求', width: 104 },
  { field: 'altitude', headerName: '高度约束 (m)', width: 130, cellClass: 'numeric', valueFormatter: p => altitudeText(p.data.altitudeConstraint) },
  { field: 'speed', headerName: '最大 IAS (kt)', width: 116, cellClass: 'numeric' },
  { field: 'annotation', headerName: '注记', width: 120, hide: true },
  { field: 'paths', headerName: '引用路径', width: 160 },
]
const rows = computed(() => props.procedure.point_uses.map(use => ({
  id: use.id, name: positionLabel(props.project, use.position_ref), role: roles[use.role] ?? use.role,
  passing: passingNames[use.passing] ?? '—', reporting: reportingNames[use.reporting] ?? '—',
  altitude: use.constraints.altitude?.value_m, altitudeConstraint: use.constraints.altitude,
  speed: use.constraints.max_ias_kt, annotation: use.annotation,
  paths: props.procedure.paths.filter(path => path.occurrences.some(item => item.anchor.point_use_id === use.id)).map(pathName).join('、') || '未用于路径',
})))
function syncSelection() {
  grid.value?.forEachNode(node => {
    const selected = props.selected.includes(node.id)
    if (node.isSelected() !== selected) node.setSelected(selected)
  })
  if (onlySelected.value) grid.value?.onFilterChanged()
}
function selectionChanged(event) {
  if (event.source === 'api' || event.source === 'rowDataChanged') return
  emit('select', event.api.getSelectedNodes().map(node => node.id))
}
function ready(event) { grid.value = event.api; syncSelection(); readColumns() }
function readColumns() { columnState.value = grid.value.getColumnState().filter(col => columns.some(def => def.field === col.colId)) }
function setColumn(id, change) { grid.value.applyColumnState({ state: [{ colId: id, ...change }] }); readColumns() }
function toggleSelected() { onlySelected.value = !onlySelected.value; grid.value.onFilterChanged() }
async function find() { searching.value = !searching.value; if (!searching.value) query.value = ''; await nextTick(); searchInput.value?.focus() }
function clear() { emit('select', []) }
function selectAll() { const ids = []; grid.value.forEachNodeAfterFilterAndSort(node => ids.push(node.id)); emit('select', ids) }
function invert() { const ids = []; grid.value.forEachNodeAfterFilterAndSort(node => { if (!props.selected.includes(node.id)) ids.push(node.id) }); emit('select', ids) }
function command(id) {
  if (id === 'clear') clear()
  else if (id === 'select-all') selectAll()
  else if (id === 'invert') invert()
  else if (id === 'find') find()
  else if (id === 'columns') { fieldsOpen.value = !fieldsOpen.value; readColumns() }
  else if (id === 'properties') emit('properties')
  else if (id === 'selected-only') toggleSelected()
  else if (id === 'locate') emit('locate')
}
watch(() => props.selected, syncSelection)
defineExpose({ command })
</script>
<template>
  <section class="workspace-view point-table" aria-label="程序用点表">
    <div class="attribute-tools">
      <button :disabled="!selected.length" @click="$emit('locate')"><UiIcon name="locate" />定位</button>
      <button :disabled="selected.length !== 1" @click="$emit('properties')"><UiIcon name="pane" />属性</button>
      <span class="tool-divider" />
      <button title="查找记录" aria-label="查找记录" :aria-pressed="searching" @click="find"><UiIcon name="search" /></button>
      <input v-if="searching" ref="searchInput" v-model="query" type="search" aria-label="搜索程序用点" @keydown.esc="query = ''; searching = false" />
      <span class="toolbar-end" />
      <button :aria-expanded="fieldsOpen" @click="command('columns')"><UiIcon name="table" />列</button>
      <div v-if="fieldsOpen" class="column-options" aria-label="表格列" @keydown.esc="fieldsOpen = false">
        <header>显示列<button aria-label="关闭列设置" @click="fieldsOpen = false">×</button></header>
        <div v-for="col in columnState" :key="col.colId">
          <label><input type="checkbox" :checked="!col.hide" :disabled="col.colId === 'name'" @change="setColumn(col.colId, { hide: !$event.target.checked })" />{{ columns.find(def => def.field === col.colId).headerName }}</label>
          <button :aria-label="'冻结 ' + columns.find(def => def.field === col.colId).headerName" :aria-pressed="!!col.pinned" @click="setColumn(col.colId, { pinned: col.pinned ? null : 'left' })">冻结</button>
        </div>
        <button @click="grid.resetColumnState(); readColumns()">恢复默认列</button>
      </div>
    </div>
    <AgGridVue class="attribute-grid" :modules="[AllCommunityModule]" :theme="theme" :column-defs="columns" :row-data="rows"
      :scrollbar-width="12"
      :default-col-def="{ resizable: true, sortable: true, minWidth: 60, suppressHeaderMenuButton: true, valueFormatter: p => p.value ?? '—', tooltipValueGetter: p => p.valueFormatted ?? p.value }"
      :get-row-id="p => p.data.id" :animate-rows="false" :row-selection="{ mode: 'multiRow', enableClickSelection: false }"
      :selection-column-def="{ pinned: 'left', width: 34, minWidth: 34, resizable: false, suppressMovable: true }"
      :quick-filter-text="query" :is-external-filter-present="() => onlySelected"
      :does-external-filter-pass="node => selected.includes(node.id)" :suppress-drag-leave-hides-columns="true"
      :locale-text="{ noRowsToShow: '没有符合条件的记录', ariaRowToggleSelection: '按空格切换行选择', ariaHeaderSelection: '选择全部记录', ariaRowSelectAll: '按空格切换全选', ariaRowSelect: '按空格选择此行', ariaRowDeselect: '按空格取消选择此行' }"
      @grid-ready="ready" @row-data-updated="syncSelection" @selection-changed="selectionChanged"
      @cell-clicked="picking && $event.column.getColId() !== 'ag-Grid-SelectionColumn' && $emit('select', [$event.data.id])"
      @model-updated="visibleCount = $event.api.getDisplayedRowCount()" />
    <footer class="attribute-status">
      <div class="record-filter" aria-label="显示记录">
        <button :aria-pressed="!onlySelected" @click="onlySelected && toggleSelected()">全部</button>
        <button :aria-pressed="onlySelected" @click="!onlySelected && toggleSelected()">所选</button>
      </div>
      <span>已选 {{ selected.length }} / {{ rows.length }}</span><span v-if="query || onlySelected">显示 {{ visibleCount }}</span>
      <button class="toolbar-end" :disabled="!selected.length" @click="clear">清除选择</button>
    </footer>
  </section>
</template>
