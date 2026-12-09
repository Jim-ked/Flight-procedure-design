<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import { request } from '../api'
import { useObjectDrafts } from '../useObjectDrafts'
import PositionPicker from './PositionPicker.vue'

const props = defineProps({ project: Object, scene: Object, objectId: String, busy: Boolean, procedureId: String, previewResult: Object })
const emit = defineEmits(['applied', 'removed', 'busy', 'draft-change'])
const chartId = computed(() => props.procedureId ? props.project.procedures.find(p => p.id === props.procedureId).chart_id : null)
const error = ref('')
const formElement = ref(null)
const pickSlot = ref(null)
const object = computed(() => props.project.wind_spirals.find(item => item.id === props.objectId))
const result = computed(() => props.previewResult || object.value?.result)
const emptyDraft = () => ({ name: `风螺旋 ${props.project.wind_spirals.length + 1}`,
  start: null, direction_point: null, ias_kt: null, altitude_m: null, isa_deviation_c: null,
  direction_mode: 'inbound',
  bank_deg: null, wind_kt: null, turn_direction: 'left', offset_m: 0,
  start_angle_deg: 0, end_angle_deg: 180, start_add_drift: false, end_add_drift: false,
  output_options: { base_circle: false, start_edge: false, end_edge: false } })
const { draft, changed, hasChanges, remember, reset: resetDraft, forget, initialize } = useObjectDrafts(() => props.objectId, object, emptyDraft)
watch(hasChanges, value => emit('draft-change', value))
watch(() => props.objectId, () => { error.value = ''; pickSlot.value = null })

const slots = computed(() => ({ start: '基准起点', direction_point: draft.value.direction_mode === 'inbound' ? '入航参考点' : '起始边方向点' }))
function selectOnMap(selection) {
  if (!pickSlot.value) return false
  if (selection.reference?.kind === 'chart_point' && selection.reference.chart_id !== chartId.value) {
    error.value = '请选择当前程序所属航图的用点。'
    return true
  }
  if (selection.reference) {
    draft.value[pickSlot.value] = selection.reference
    pickSlot.value = null
    error.value = ''
    return true
  }
  const kind = { fixes: 'fix', navaids: 'navaid', obstacles: 'obstacle', airport: 'airport' }[selection.dataset]
  if (!kind) {
    error.value = '跑道位置请在下拉框中选择方向与位置。'
    return true
  }
  draft.value[pickSlot.value] = kind === 'airport' ? { kind, role: 'arp' } : { kind, id: selection.id }
  pickSlot.value = null
  error.value = ''
  return true
}
async function submit() {
  error.value = ''
  emit('busy', true)
  try {
    const existing = object.value
    const draftKey = props.objectId
    const createUrl = '/wind-spirals' + (props.procedureId ? '?procedure_id=' + encodeURIComponent(props.procedureId) : '')
    const state = await request(existing ? `/wind-spirals/${existing.id}` : createUrl, existing ? 'PUT' : 'POST', draft.value)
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
    await request(`/wind-spirals/${id}`, 'DELETE')
    emit('removed', id)
    await nextTick()
    forget(id)
  } catch (failure) { error.value = failure.message }
  finally { emit('busy', false) }
}
function reset() { resetDraft(); error.value = ''; pickSlot.value = null }
function setParameters(values) {
  for (const key of ['ias_kt', 'altitude_m', 'isa_deviation_c', 'bank_deg', 'wind_kt']) if (key in values) draft.value[key] = values[key]
}
defineExpose({ selectOnMap, picking: pickSlot, cancelPick: () => { pickSlot.value = null },
  inputs: draft, object, changed, setParameters, initializeParameters: initialize, reset, remove, submit: () => formElement.value.requestSubmit() })
</script>

<template>
  <section class="nominal-editor spiral-editor workspace-view" aria-label="螺旋绘图设置">
    <header class="nominal-heading"><h1>绘图设置</h1><span class="tag" :class="{ stale: changed }">{{ previewResult ? '预览 · 未应用' : object ? changed ? '参数未应用' : '已生成' : '新建' }}</span></header>
    <form ref="formElement" @submit.prevent="submit">
      <div class="nominal-inputs">
        <fieldset :disabled="busy">
          <div class="spiral-name-row">
            <label class="performance-field name-field">名称<input v-model="draft.name" required /></label>
            <select v-model="draft.turn_direction" aria-label="转向"><option value="left">左转</option><option value="right">右转</option></select>
          </div>
          <label>方向基准<select v-model="draft.direction_mode" @change="pickSlot = null"><option value="inbound">入航方向</option><option value="start_edge">起始边方向</option></select></label>
          <PositionPicker v-for="(name, slot) in slots" :key="slot" v-model="draft[slot]" :label="name" :project="project" :scene="scene" :chart-id="chartId" :picking="pickSlot === slot"
            :help="slot === 'direction_point' ? (draft.direction_mode === 'inbound' ? '参考点指向基准起点为入航方向' : '基准起点指向该点为基圆圆心方向') : '零参数角、无外扩时的基圆起点'"
            @pick="pickSlot = pickSlot === slot ? null : slot" />
          <div v-if="pickSlot" class="pick-status" role="status">选取{{ slots[pickSlot] }}<button type="button" @click="pickSlot = null">取消</button></div>
          <label class="performance-field">初始外扩 (m)<input v-model.number="draft.offset_m" type="number" step="any" min="0" required /></label>
          <div class="spiral-angles">
            <div v-for="(name, key) in { start: '起始', end: '终止' }" :key="key">
              <label class="performance-field">{{ name }}参数角 (°)<input v-model.number="draft[`${key}_angle_deg`]" type="number" step="any" min="0" max="360" required /></label>
              <label class="spiral-check"><input v-model="draft[`${key}_add_drift`]" type="checkbox" :aria-label="`${name}角加偏流`" />加偏流</label>
            </div>
          </div>
          <details class="spiral-options"><summary>辅助图形</summary>
            <div><label v-for="(name, key) in { base_circle: '基圆', start_edge: '起始边', end_edge: '终止边' }" :key="key" class="spiral-check"><input v-model="draft.output_options[key]" type="checkbox" />{{ name }}</label></div>
          </details>
        </fieldset>
        <div v-if="error" class="error-message" role="alert">{{ error }}</div>
      </div>
      <dl v-if="result" class="nominal-values spiral-values" aria-label="螺旋结果">
        <div><dt>转弯半径</dt><dd>{{ result.performance.radius_m.toFixed(2) }} m</dd></div>
        <div><dt>偏流角</dt><dd>{{ result.performance.wind.drift_deg.toFixed(2) }}°</dd></div>
        <div><dt>实际参数范围</dt><dd>{{ result.curve.start_angle_deg.toFixed(2) }}° → {{ result.curve.end_angle_deg.toFixed(2) }}°</dd></div>
      </dl>

    </form>
  </section>
</template>
