<script setup>
import { computed, ref, watch } from 'vue'
import { request } from '../api'
import PositionPicker from './PositionPicker.vue'
import { useObjectDrafts } from '../useObjectDrafts'

const props = defineProps({ project: Object, objectId: String, busy: Boolean, procedureId: String })
const emit = defineEmits(['applied', 'removed', 'busy', 'draft-change'])
const error = ref('')
const pickSlot = ref(null)
const object = computed(() => props.project.nominal_turns.find(item => item.id === props.objectId))
const emptyDraft = () => ({ name: `标称转弯 ${props.project.nominal_turns.length + 1}`,
  start: null, turn_point: null, ias_kt: null, altitude_m: null, isa_deviation_c: null,
  bank_deg: null, turn_direction: 'left', end: { kind: 'turn_angle', angle_deg: null } })
const { draft, changed, hasChanges, remember, reset: resetDraft, forget } = useObjectDrafts(() => props.objectId, object, emptyDraft)
watch(hasChanges, value => emit('draft-change', value))
watch(() => props.objectId, () => { error.value = ''; pickSlot.value = null })
const slots = computed(() => ({ start: '起点', turn_point: '转弯点', ...(draft.value.end.kind === 'exit_point' ? { exit_point: '出口点' } : {}) }))
const fields = [
  { key: 'ias_kt', label: '指示空速 IAS (kt)', min: 0.000001 },
  { key: 'altitude_m', label: '计算高度 (m)' },
  { key: 'isa_deviation_c', label: 'ISA 温差 (°C)' },
  { key: 'bank_deg', label: '坡度角 (°)', min: 0.000001, max: 89.999999 },
]
function setPosition(slot, value) {
  if (slot === 'exit_point') draft.value.end.exit_point = value
  else draft.value[slot] = value
}
function selectOnMap(selection) {
  if (!pickSlot.value) return false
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
    if (!existing) remember(draftKey, emptyDraft())
  } catch (failure) { error.value = failure.message }
  finally { emit('busy', false) }
}
async function remove() {
  emit('busy', true)
  error.value = ''
  try {
    const id = object.value.id
    await request(`/nominal-turns/${id}`, 'DELETE')
    forget(id)
    emit('removed', id)
  } catch (failure) { error.value = failure.message }
  finally { emit('busy', false) }
}
function reset() {
  resetDraft()
  error.value = ''
  pickSlot.value = null
}
defineExpose({ selectOnMap, picking: pickSlot, cancelPick: () => { pickSlot.value = null } })
</script>

<template>
  <section class="nominal-editor workspace-view" aria-label="标称局部转弯工具">
    <header class="nominal-heading"><h1>{{ object ? '编辑转弯' : '标称局部转弯' }}</h1><span class="tag" :class="{ stale: changed }">{{ object ? changed ? '参数未应用' : '已生成' : '新建' }}</span></header>
    <form @submit.prevent="submit">
      <div class="nominal-inputs">
        <fieldset :disabled="busy">
          <label class="performance-field name-field">名称<input v-model="draft.name" required /></label>
          <div class="form-row">
            <label>转向<select v-model="draft.turn_direction"><option value="left">左转</option><option value="right">右转</option></select></label>
            <label>终止方式<select :value="draft.end.kind" @change="changeEnd"><option value="turn_angle">指定转角</option><option value="exit_point">连接出口点</option></select></label>
          </div>
          <PositionPicker v-for="(name, slot) in slots" :key="slot" :label="name" :project="project" :picking="pickSlot === slot"
            :model-value="slot === 'exit_point' ? draft.end.exit_point : draft[slot]" @update:model-value="setPosition(slot, $event)"
            @pick="pickSlot = pickSlot === slot ? null : slot" />
          <div v-if="pickSlot" class="pick-status" role="status">选取{{ slots[pickSlot] }}<button type="button" @click="pickSlot = null">取消</button></div>
          <div class="performance-fields nominal-fields">
            <label v-for="field in fields" :key="field.key" class="performance-field">{{ field.label }}
              <input v-model.number="draft[field.key]" type="number" step="any" required :min="field.min" :max="field.max" />
            </label>
            <label v-if="draft.end.kind === 'turn_angle'" class="performance-field angle-field">转角 (°)<input v-model.number="draft.end.angle_deg" type="number" step="any" min="0.000001" max="360" required /></label>
          </div>
        </fieldset>
        <div v-if="error" class="error-message" role="alert">{{ error }}</div>
      </div>
      <dl v-if="object" class="nominal-values" aria-label="转弯结果">
        <div><dt>真空速 TAS</dt><dd>{{ object.result.performance.tas_kt.toFixed(2) }} kt</dd></div>
        <div><dt>转弯半径</dt><dd>{{ object.result.performance.radius_m.toFixed(2) }} m</dd></div>
        <div><dt>实际转角</dt><dd>{{ Math.abs(object.result.geometry.arc.sweep_deg).toFixed(2) }}°</dd></div>
      </dl>
      <footer class="nominal-actions">
        <button v-if="object" type="button" class="danger-text" :disabled="busy" @click="remove">删除</button>
        <button type="button" :disabled="busy || !changed" @click="reset">还原</button>
        <button type="submit" class="primary" :disabled="busy || (object && !changed)">{{ busy ? '处理中…' : object ? '更新' : '生成' }}</button>
      </footer>
    </form>
  </section>
</template>
