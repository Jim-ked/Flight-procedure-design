<script setup>
import { computed, nextTick, onDeactivated, ref, shallowRef, watch } from 'vue'
import { AgGridVue } from 'ag-grid-vue3'
import { AllCommunityModule, themeQuartz } from 'ag-grid-community'
import { request } from '../api'
import { legLabel, positionLabel, runwayRoles } from '../display'

const props = defineProps({ project: Object, scene: Object, chartId: String, procedureId: String, selection: Object, busy: Boolean })
const emit = defineEmits(['updated', 'busy', 'select', 'locate', 'picking', 'draft-change', 'new-turn', 'edit-turn', 'select-turn', 'locate-turn'])
const owner = computed(() => props.project.procedures.find(p => p.id === props.procedureId))
const chart = computed(() => props.project.charts.find(c => c.id === (owner.value?.chart_id ?? props.chartId)))
const grid = shallowRef(null)
const selectedId = ref(null), mode = ref(null), dialog = ref(null), menu = ref(null), menuElement = ref(null)
const pickSlot = ref(null)
const referenceId = ref(''), start = ref(''), end = ref(''), error = ref('')
const titles = { reference: '引用已有航段', remove: '删除航段' }
const users = legId => props.project.procedures.filter(p => p.chart_id === chart.value.id && p.leg_uses.some(u => u.leg_id === legId)).map(p => p.name)
const rows = computed(() => {
  if (!chart.value) return []
  const items = owner.value ? owner.value.leg_uses.map(use => ({ id: use.id, leg: chart.value.legs.find(l => l.id === use.leg_id) })) : chart.value.legs.map(leg => ({ id: leg.id, leg }))
  const lines = items.map(({ id, leg }) => {
    const geometry = props.scene.leg_tracks.find(t => t.chart_id === chart.value.id && t.id === leg.id)
    return { id, leg, kind: '直线', name: legLabel(props.project, leg), start: leg.definition ? positionLabel(props.project, leg.definition.start) : '—',
      end: leg.definition ? positionLabel(props.project, leg.definition.end) : '—',
      distance: geometry?.distance_m, bearing: geometry?.initial_true_bearing_deg, users: users(leg.id).join('、') || '未引用' }
  })
  const turns = props.project.nominal_turns.filter(t => owner.value ? t.procedure_id === owner.value.id
    : props.project.procedures.some(p => p.chart_id === chart.value.id && p.id === t.procedure_id))
  return [...lines, ...turns.map(turn => ({ id: 'turn:' + turn.id, turn, kind: '局部标称转弯',
    turnPoint: positionLabel(props.project, turn.inputs.turn_point), name: turn.inputs.name, start: positionLabel(props.project, turn.inputs.start),
    end: turn.inputs.end.kind === 'exit_point' ? positionLabel(props.project, turn.inputs.end.exit_point) : '转角 ' + turn.inputs.end.angle_deg + '°',
    users: props.project.procedures.find(p => p.id === turn.procedure_id).name }))]
})
const selected = computed(() => rows.value.find(r => r.id === selectedId.value))
watch(selectedId, () => grid.value?.redrawRows())
watch(() => props.selection, selection => {
  if (selection?.dataset === 'leg_tracks' && selected.value?.leg?.id !== selection.id) selectedId.value = rows.value.find(r => r.leg?.id === selection.id)?.id ?? null
  if (selection?.dataset === 'nominal_turns') selectedId.value = 'turn:' + selection.id
}, { immediate: true })
const columns = computed(() => [
  { field: 'kind', headerName: '构造', width: 120, pinned: 'left' },
  { field: 'start', headerName: '起点', width: 110, pinned: 'left' },
  { field: 'turnPoint', headerName: '转弯起点', width: 110, valueFormatter: p => p.value ?? '—' },
  { field: 'end', headerName: '终点 / 终止条件', width: 145 },
  { field: 'distance', headerName: '距离 (m)', width: 110, cellClass: 'numeric', valueFormatter: p => p.value == null ? '—' : p.value.toFixed(2) },
  { field: 'bearing', headerName: '起始真航向 (°)', width: 130, cellClass: 'numeric', valueFormatter: p => p.value == null ? '—' : p.value.toFixed(3) },
  { field: 'users', headerName: '使用程序', width: 180 },
])
const theme = themeQuartz.withParams({ fontFamily: '"Segoe UI", "Microsoft YaHei", sans-serif', fontSize: 13, headerFontSize: 13,
  rowHeight: 25, headerHeight: 28, spacing: 4, cellHorizontalPadding: 8, borderRadius: 0, wrapperBorderRadius: 0,
  borderColor: '#cbd1d9', headerBackgroundColor: '#eef1f5', selectedRowBackgroundColor: '#deedfc', rowHoverColor: '#f0f6fc',
  accentColor: '#0078d4', columnBorder: true, rowBorder: true, wrapperBorder: false })
const endpoints = computed(() => {
  const data = props.project.datasets
  const group = (name, refs) => ({ name, options: refs.map(value => ({ value: JSON.stringify(value), label: positionLabel(props.project, value) })) })
  return [group('定位点', data.fixes.map(f => ({ kind: 'fix', id: f.id }))),
    group('导航台', data.navaids.map(n => ({ kind: 'navaid', id: n.id }))),
    group('跑道位置', data.runways.flatMap(r => r.directions.flatMap(d => Object.keys(runwayRoles).map(role => ({ kind: 'runway', id: r.id, direction_id: d.id, role }))))) ]
})
const shared = computed(() => selected.value?.leg && props.project.procedures
  .filter(p => p.chart_id === chart.value.id)
  .reduce((count, p) => count + p.leg_uses.filter(u => u.leg_id === selected.value.leg.id).length, 0) > 1)
const actions = computed(() => selected.value?.turn ? [{ id: 'define', label: '编辑标称转弯…' }] : [
  { id: 'define', label: '编辑直线…' },
  ...(owner.value ? [...(shared.value ? [{ id: 'independent', label: '改为独用' }] : []),
    { id: 'detach', label: '移除本次使用' }] : [{ id: 'remove', label: '删除航段…' }]),
])
function choose(id) {
  if (props.busy || mode.value) return
  selectedId.value = id
  if (selected.value) emit(selected.value.turn ? 'select-turn' : 'select', selected.value.turn?.id ?? selected.value.leg.id)
}
async function openMenu(event) {
  event.event.preventDefault()
  if (props.busy || mode.value) return
  choose(event.data.id)
  menu.value = { x: event.event.clientX, y: event.event.clientY }
  await nextTick()
  const box = menuElement.value.getBoundingClientRect()
  menu.value = { x: Math.max(4, Math.min(menu.value.x, innerWidth - box.width - 4)), y: Math.max(4, Math.min(menu.value.y, innerHeight - box.height - 4)) }
  menuElement.value.querySelector('button').focus()
}
watch(pickSlot, value => emit('picking', Boolean(value)))
watch(mode, value => emit('draft-change', ['add', 'define'].includes(value)))
function finish() {
  if (props.busy) return
  mode.value = null; pickSlot.value = null; error.value = ''
}
function selectOnMap(selection) {
  if (!pickSlot.value || props.busy) return
  let reference = selection.reference
  if (!reference && ['fixes', 'navaids'].includes(selection.dataset)) reference = { kind: selection.dataset === 'fixes' ? 'fix' : 'navaid', id: selection.id }
  if (!reference || !['fix', 'navaid', 'runway'].includes(reference.kind)) {
    error.value = '请选择定位点或导航台；跑道位置可在下拉框中选择。'
    return
  }
  if (pickSlot.value === 'start') { start.value = JSON.stringify(reference); pickSlot.value = 'end' }
  else {
    end.value = JSON.stringify(reference)
    pickSlot.value = null
  }
}
async function edit(action) {
  if (props.busy) return
  menu.value = null; error.value = ''
  if (action === 'define' && selected.value?.turn) { emit('edit-turn', selected.value.turn.id); return }
  const uses = '/procedures/' + encodeURIComponent(owner.value?.id) + '/leg-uses/' + encodeURIComponent(selectedId.value)
  if (action === 'detach') return apply(action, 'DELETE', uses)
  if (action === 'independent') return apply(action, 'POST', uses + '/independent', {})
  mode.value = action
  referenceId.value = ''
  start.value = action === 'define' && selected.value?.leg.definition ? JSON.stringify(selected.value.leg.definition.start) : ''
  end.value = action === 'define' && selected.value?.leg.definition ? JSON.stringify(selected.value.leg.definition.end) : ''
  pickSlot.value = action === 'add' ? 'start' : null
  if (['add', 'define'].includes(action)) return
  await nextTick(); dialog.value.showModal()
}
function close() { finish() }
onDeactivated(() => { menu.value = null; mode.value = null; pickSlot.value = null })
defineExpose({ selectOnMap, finish })
async function apply(action, method, suffix, body) {
  const change = { action, chartId: chart.value.id, procedureId: owner.value?.id, id: selectedId.value, legId: selected.value?.leg?.id }
  emit('busy', true); error.value = ''
  try {
    const state = await request(suffix, method, body)
    emit('updated', { ...change, state })
    mode.value = null; pickSlot.value = null
    if (action === 'add') selectedId.value = state.use?.id ?? state.leg.id
    if (action === 'reference') selectedId.value = state.id
    if (['remove', 'detach'].includes(action)) selectedId.value = null
  } catch (failure) { error.value = failure.message }
  finally { emit('busy', false) }
}
function submit() {
  const base = '/charts/' + encodeURIComponent(chart.value.id) + '/legs'
  const leg = base + '/' + encodeURIComponent(selected.value?.leg?.id)
  const uses = '/procedures/' + encodeURIComponent(owner.value?.id) + '/leg-uses'
  const action = mode.value
  if (action === 'add') return apply(action, 'POST', owner.value ? '/procedures/' + encodeURIComponent(owner.value.id) + '/legs' : base,
    { definition: { kind: 'geodesic', start: JSON.parse(start.value), end: JSON.parse(end.value) } })
  if (action === 'reference') return apply(action, 'POST', uses, { leg_id: referenceId.value })
  if (action === 'define') return apply(action, 'PUT', leg, { definition: { kind: 'geodesic', start: JSON.parse(start.value), end: JSON.parse(end.value) } })
  return apply(action, 'DELETE', leg)
}
</script>

<template>
  <section class="workspace-view leg-table" :aria-label="owner ? '程序航迹构造表' : '航图航迹构造表'">
    <div class="attribute-tools">
      <button v-if="owner" :disabled="busy || !!mode" @click="$emit('new-turn')">局部标称转弯</button>
      <button :disabled="busy || !!mode" @click="edit('add')">绘制直线</button>
      <button v-if="owner" :disabled="busy || !!mode" @click="edit('reference')">引用已有</button>
      <button :disabled="busy || !!mode || !selected" @click="edit('define')">编辑</button>
      <button :disabled="!selected?.turn && !selected?.leg?.definition" @click="$emit(selected.turn ? 'locate-turn' : 'locate', selected.turn?.id ?? selected.leg.id)">定位</button>
      <span class="toolbar-end" />
      <button v-if="!selected?.turn" :disabled="busy || !!mode || !selected" @click="edit(owner ? 'detach' : 'remove')">{{ owner ? '移除使用' : '删除' }}</button>
    </div>
    <form v-if="['add', 'define'].includes(mode)" class="line-inputs" aria-label="直线绘制" @submit.prevent="submit">
      <label v-for="slot in ['start', 'end']" :key="slot">{{ slot === 'start' ? '起点' : '终点' }}
        <select :aria-label="slot === 'start' ? '起点' : '终点'" :value="slot === 'start' ? start : end" required :disabled="busy"
          @change="slot === 'start' ? start = $event.target.value : end = $event.target.value">
          <option value="" disabled>选择点位</option><optgroup v-for="group in endpoints" :key="group.name" :label="group.name"><option v-for="p in group.options" :key="p.value" :value="p.value">{{ p.label }}</option></optgroup>
        </select>
        <button type="button" :aria-label="slot === 'start' ? '图面选取起点' : '图面选取终点'" :aria-pressed="pickSlot === slot" :disabled="busy" @click="pickSlot = slot">⌖</button>
      </label>
      <button type="submit" :disabled="busy || !start || !end">{{ mode === 'add' ? '绘制' : '更新' }}</button>
      <button type="button" :disabled="busy" @click="finish">{{ mode === 'add' ? '结束' : '取消' }}</button>
      <span class="pick-prompt" v-if="pickSlot">{{ pickSlot === 'start' ? '选择起点' : '选择终点' }} · Esc 结束</span>
      <span v-if="mode === 'define'" class="pick-prompt">使用程序：{{ selected.users }}</span>
    </form>
    <p v-if="error && (!mode || ['add', 'define'].includes(mode))" role="alert" class="error-message">{{ error }}</p>
    <AgGridVue class="attribute-grid" :modules="[AllCommunityModule]" :theme="theme" :column-defs="columns" :row-data="rows"
      :default-col-def="{ resizable: true, sortable: false, minWidth: 55, suppressHeaderMenuButton: true, tooltipValueGetter: p => p.value }"
      :scrollbar-width="12" :get-row-id="p => p.data.id" :animate-rows="false" :suppress-context-menu="true" :prevent-default-on-context-menu="true"
      :row-class-rules="{ 'leg-selected': p => p.data.id === selectedId }" @grid-ready="grid = $event.api"
      :locale-text="{ noRowsToShow: '无航迹构造' }" @cell-clicked="choose($event.data.id)" @cell-context-menu="openMenu"
 />
    <footer class="attribute-status"><span>{{ rows.length }} 项构造</span><span v-if="selected">{{ selected.name }}</span></footer>
    <Teleport to="body">
      <div v-if="menu" class="leg-menu-cover" @pointerdown.self="menu = null" @contextmenu.prevent.self="menu = null" @keydown.esc="menu = null">
        <div ref="menuElement" class="leg-menu" role="menu" aria-label="航段操作" :style="{ left: menu.x + 'px', top: menu.y + 'px' }">
          <button v-for="item in actions" :key="item.id" role="menuitem" :disabled="item.disabled" @click="edit(item.id)">{{ item.label }}</button>
        </div>
      </div>
      <dialog v-if="mode && !['add', 'define'].includes(mode)" ref="dialog" class="leg-dialog" :aria-label="titles[mode]" @cancel.prevent="close">
        <form @submit.prevent="submit">
          <header class="dialog-header"><h2>{{ titles[mode] }}</h2></header>
          <div class="dialog-body">
            <label v-if="mode === 'reference'">航段<select aria-label="航段" v-model="referenceId" required :disabled="busy">
              <option value="" disabled>选择航段</option><option v-for="leg in chart.legs" :key="leg.id" :value="leg.id">{{ legLabel(project, leg) }} · {{ users(leg.id).join('、') || '未引用' }}</option>
            </select></label>
            <p v-if="mode === 'remove'">{{ titles[mode] }}“{{ selected.name }}”？</p>
            <p v-if="mode === 'remove'">使用程序：{{ selected.users }}</p>
            <p v-if="error" role="alert" class="error-message">{{ error }}</p>
          </div>
          <footer class="dialog-footer"><button type="button" :disabled="busy" @click="close">取消</button><button type="submit" class="primary" :disabled="busy">确定</button></footer>
        </form>
      </dialog>
    </Teleport>
  </section>
</template>
<style scoped>
.line-inputs { display: flex; flex-wrap: wrap; align-items: center; gap: 5px; padding: 5px; border-bottom: 1px solid var(--line); font-size: 12px; }
.line-inputs label { display: flex; align-items: center; gap: 3px; flex: 1 1 170px; min-width: 0; }
.line-inputs select { min-width: 0; flex: 1; padding: 3px; font-size: 12px; }
.line-inputs button { padding: 3px 6px; font-size: 12px; }
.pick-prompt { color: #526579; }
.leg-table :deep(.leg-selected) { background: #deedfc; }
.leg-menu-cover { position: fixed; inset: 0; z-index: 100; }
.leg-menu { position: fixed; width: 178px; padding: 4px; background: white; border: 1px solid #aebaca; box-shadow: 2px 3px 8px #0003; }
.leg-menu button { display: block; width: 100%; padding: 7px 10px; text-align: left; border: 0; background: white; font-size: 12px; }
.leg-menu button:hover, .leg-menu button:focus-visible { background: #e2effd; }
.leg-dialog { width: min(420px, calc(100vw - 32px)); }
.leg-dialog .dialog-body, .leg-dialog label { display: grid; gap: 8px; }
.leg-dialog .dialog-body { gap: 12px; }
.leg-dialog p { margin: 0; overflow-wrap: anywhere; }
</style>
