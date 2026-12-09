<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import { request } from '../api'
import PositionPicker from './PositionPicker.vue'
import { useObjectDrafts } from '../useObjectDrafts'

const props = defineProps({ project: Object, scene: Object, objectId: String, busy: Boolean, procedureId: String, previewResult: Object })
const emit = defineEmits(['applied', 'removed', 'busy', 'draft-change'])
const chartId = computed(() => props.procedureId ? props.project.procedures.find(p => p.id === props.procedureId).chart_id : null)
const error = ref('')
const formElement = ref(null)
const pickSlot = ref(null)
const object = computed(() => props.project.nominal_turns.find(item => item.id === props.objectId))
const result = computed(() => props.previewResult || object.value?.result)
const emptyDraft = () => ({ name: `标称转弯 ${props.project.nominal_turns.length + 1}`,
  start: null, turn_point: null, ias_kt: null, altitude_m: null, isa_deviation_c: null,
  bank_deg: null, turn_direction: 'left', end: { kind: 'turn_angle', angle_deg: null } })
const { draft, changed, hasChanges, remember, reset: resetDraft, forget, initialize } = useObjectDrafts(() => props.objectId, object, emptyDraft)
watch(hasChanges, value => emit('draft-change', value))
watch(() => props.objectId, () => { error.value = ''; pickSlot.value = null })
const slots = computed(() => ({ start: '起点', turn_point: '转弯点', ...(draft.value.end.kind === 'exit_point' ? { exit_point: '出口点' } : {}) }))

function setPosition(slot, value) {
  if (slot === 'exit_point') draft.value.end.exit_point = value
  else draft.value[slot] = value
}
function selectOnMap(selection) {
  if (!pickSlot.value) return false
  if (selection.reference?.kind === 'chart_point' && selection.reference.chart_id !== chartId.value) {
    error.value = '请选择当前程序所属航图的用点。'
    return true
  }
  if (selection.reference) {
    setPosition(pickSlot.value, selection.reference)
    pickSlot.value = null
    error.value = ''
    return true
  }
  const kind = { fixes: 'fix', navaids: 'navaid', obstacles: 'obstacle', airport: 'airport' }[selection.dataset]
  if (!kind) {
    error.value = selection.dataset === 'runways' ? '跑道位置请在下拉框中选择方向与位置。' : '请选择基础数据点。'
    return true
  }
  setPosition(pickSlot.value, kind === 'airport' ? { kind, role: 'arp' } : { kind, id: selection.id })
  pickSlot.value = null
  error.value = ''
  return true
}
function changeEnd(event) {
  draft.value.end = event.target.value === 'turn_angle'
    ? { kind: 'turn_angle', angle_deg: null } : { kind: 'exit_point', exit_point: null }
  pickSlot.value = null
}
async function submit() {
  error.value = ''
  emit('busy', true)
  try {
    const existing = object.value
    const draftKey = props.objectId
    const createUrl = '/nominal-turns' + (props.procedureId ? '?procedure_id=' + encodeURIComponent(props.procedureId) : '')
    const state = await request(existing ? `/nominal-turns/${existing.id}` : createUrl, existing ? 'PUT' : 'POST', draft.value)
    remember(state.object.id, state.object.inputs)
    pickSlot.value = null
    emit('applied', state)
    if (!existing) remember(draftKey, emptyDraft(), false)
  } catch (failure) { error.value = failure.message }
  finally { emit('busy', false) }
}
async function remove() {
  emit('busy', true)
  error.value = ''
  try {
    const id = object.value.id
    await request(`/nominal-turns/${id}`, 'DELETE')
    emit('removed', id)
    await nextTick()
    forget(id)
  } catch (failure) { error.value = failure.message }
  finally { emit('busy', false) }
}
function reset() {
  resetDraft()
  error.value = ''
  pickSlot.value = null
}
function setParameters(values) {
  for (const key of ['ias_kt', 'altitude_m', 'isa_deviation_c', 'bank_deg']) if (key in values) draft.value[key] = values[key]
}
defineExpose({ selectOnMap, picking: pickSlot, cancelPick: () => { pickSlot.value = null },
  inputs: draft, object, changed, setParameters, initializeParameters: initialize, reset, remove, submit: () => formElement.value.requestSubmit() })
</script>

<template>
  <section class="nominal-editor workspace-view" aria-label="航迹绘图设置">
    <header class="nominal-heading"><h1>绘图设置</h1><span class="tag" :class="{ stale: changed }">{{ previewResult ? '预览 · 未应用' : object ? changed ? '参数未应用' : '已生成' : '新建' }}</span></header>
    <form ref="formElement" @submit.prevent="submit">
      <div class="nominal-inputs">
        <fieldset :disabled="busy">
          <label class="performance-field name-field">名称<input v-model="draft.name" required /></label>
          <div class="form-row">
            <label>转向<select v-model="draft.turn_direction"><option value="left">左转</option><option value="right">右转</option></select></label>
            <label>终止方式<select :value="draft.end.kind" @change="changeEnd"><option value="turn_angle">指定转角</option><option value="exit_point">连接出口点</option></select></label>
          </div>
          <PositionPicker v-for="(name, slot) in slots" :key="slot" :label="name" :project="project" :scene="scene" :chart-id="chartId" :picking="pickSlot === slot"
            :model-value="slot === 'exit_point' ? draft.end.exit_point : draft[slot]" @update:model-value="setPosition(slot, $event)"
            @pick="pickSlot = pickSlot === slot ? null : slot" />
          <div v-if="pickSlot" class="pick-status" role="status">选取{{ slots[pickSlot] }}<button type="button" @click="pickSlot = null">取消</button></div>
          <label v-if="draft.end.kind === 'turn_angle'" class="performance-field angle-field">转角 (°)<input v-model.number="draft.end.angle_deg" type="number" step="any" min="0.000001" max="360" required /></label>
        </fieldset>
        <div v-if="error" class="error-message" role="alert">{{ error }}</div>
      </div>
      <dl v-if="result" class="nominal-values" aria-label="转弯结果">
        <div><dt>真空速 TAS</dt><dd>{{ result.performance.tas_kt.toFixed(2) }} kt</dd></div>
        <div><dt>转弯半径</dt><dd>{{ result.performance.radius_m.toFixed(2) }} m</dd></div>
        <div><dt>实际转角</dt><dd>{{ Math.abs(result.geometry.arc.sweep_deg).toFixed(2) }}°</dd></div>
      </dl>

    </form>
  </section>
</template>
