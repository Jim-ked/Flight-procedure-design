<script setup>
import { computed, ref, watch } from 'vue'
import { request } from '../api'
import { useObjectDrafts } from '../useObjectDrafts'
import PositionPicker from './PositionPicker.vue'

const props = defineProps({ project: Object, objectId: String, busy: Boolean, procedureId: String })
const emit = defineEmits(['applied', 'removed', 'busy', 'draft-change'])
const error = ref('')
const pickSlot = ref(null)
const object = computed(() => props.project.wind_spirals.find(item => item.id === props.objectId))
const emptyDraft = () => ({ name: `单风螺旋 ${props.project.wind_spirals.length + 1}`,
  start: null, direction_point: null, ias_kt: null, altitude_m: null, isa_deviation_c: null,
  bank_deg: null, wind_kt: null, turn_direction: 'left', offset_m: 0,
  start_angle_deg: 0, end_angle_deg: 180, start_add_drift: false, end_add_drift: false,
  output_options: { base_circle: false, start_edge: false, end_edge: false } })
const { draft, changed, hasChanges, remember, reset: resetDraft, forget } = useObjectDrafts(() => props.objectId, object, emptyDraft)
watch(hasChanges, value => emit('draft-change', value))
watch(() => props.objectId, () => { error.value = ''; pickSlot.value = null })
const fields = [
  { key: 'ias_kt', label: '指示空速 IAS (kt)', min: 0.000001 },
  { key: 'altitude_m', label: '计算高度 (m)' },
  { key: 'isa_deviation_c', label: 'ISA 温差 (°C)' },
  { key: 'bank_deg', label: '坡度角 (°)', min: 0.000001, max: 89.999999 },
  { key: 'wind_kt', label: '风速 (kt)', min: 0 },
  { key: 'offset_m', label: '初始外扩 (m)', min: 0 },
]
const slots = { start: '基准起点', direction_point: '方向点' }
function selectOnMap(selection) {
  if (!pickSlot.value) return false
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
    if (!existing) remember(draftKey, emptyDraft())
  } catch (failure) { error.value = failure.message }
  finally { emit('busy', false) }
}
async function remove() {
  emit('busy', true)
  error.value = ''
  try {
    const id = object.value.id
    await request(`/wind-spirals/${id}`, 'DELETE')
    forget(id)
    emit('removed', id)
  } catch (failure) { error.value = failure.message }
  finally { emit('busy', false) }
}
function reset() { resetDraft(); error.value = ''; pickSlot.value = null }
defineExpose({ selectOnMap, picking: pickSlot, cancelPick: () => { pickSlot.value = null } })
</script>

<template>
  <section class="nominal-editor spiral-editor workspace-view" aria-label="单风螺旋工具">
    <header class="nominal-heading"><h1>单风螺旋</h1><span class="tag" :class="{ stale: changed }">{{ object ? changed ? '参数未应用' : '已生成' : '新建' }}</span></header>
    <form @submit.prevent="submit">
      <div class="nominal-inputs">
        <fieldset :disabled="busy">
          <div class="spiral-name-row">
            <label class="performance-field name-field">名称<input v-model="draft.name" required /></label>
            <select v-model="draft.turn_direction" aria-label="转向"><option value="left">左转</option><option value="right">右转</option></select>
          </div>
          <PositionPicker v-for="(name, slot) in slots" :key="slot" v-model="draft[slot]" :label="name" :project="project" :picking="pickSlot === slot"
            :help="slot === 'direction_point' ? '基圆圆心位于基准起点指向该点的方向' : '零参数角、无外扩时的基圆起点'"
            @pick="pickSlot = pickSlot === slot ? null : slot" />
          <div v-if="pickSlot" class="pick-status" role="status">选取{{ slots[pickSlot] }}<button type="button" @click="pickSlot = null">取消</button></div>
          <div class="performance-fields nominal-fields">
            <label v-for="field in fields" :key="field.key" class="performance-field">{{ field.label }}
              <input v-model.number="draft[field.key]" type="number" step="any" required :min="field.min" :max="field.max" />
            </label>
          </div>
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
      <dl v-if="object" class="nominal-values spiral-values" aria-label="螺旋结果">
        <div><dt>转弯半径</dt><dd>{{ object.result.performance.radius_m.toFixed(2) }} m</dd></div>
        <div><dt>偏流角</dt><dd>{{ object.result.performance.wind.drift_deg.toFixed(2) }}°</dd></div>
        <div><dt>实际参数范围</dt><dd>{{ object.result.curve.start_angle_deg.toFixed(2) }}° → {{ object.result.curve.end_angle_deg.toFixed(2) }}°</dd></div>
      </dl>
      <footer class="nominal-actions">
        <button v-if="object" type="button" class="danger-text" :disabled="busy" @click="remove">删除</button>
        <button type="button" :disabled="busy || !changed" @click="reset">还原</button>
        <button type="submit" class="primary" :disabled="busy || (object && !changed)">{{ busy ? '处理中…' : object ? '更新' : '生成' }}</button>
      </footer>
    </form>
  </section>
</template>
