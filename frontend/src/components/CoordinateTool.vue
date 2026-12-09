<script setup>
import { computed, onBeforeUnmount, reactive, ref, watch } from 'vue'
import { request } from '../api'
import CoordinatePosition from './CoordinatePosition.vue'
import UiIcon from './UiIcon.vue'

const props = defineProps({ project: Object, chartId: String, actions: Array, active: Boolean, busy: Boolean })
defineEmits(['back'])
const action = ref('coordinates.projection_forward')
const definitions = {
  'coordinates.projection_forward': { path: '/projection-forward', slots: { position: '位置' } },
  'coordinates.projection_inverse': { path: '/projection-inverse', slots: {} },
  'coordinates.geodesic_direct': { path: '/geodesic-direct', slots: { origin: '起算点' } },
  'coordinates.geodesic_inverse': { path: '/geodesic-inverse', slots: { start: '起点', end: '终点' } },
}
const drafts = reactive({
  'coordinates.projection_forward': { position: null },
  'coordinates.projection_inverse': { east_m: null, north_m: null },
  'coordinates.geodesic_direct': { origin: null, true_bearing_deg: null, distance_m: null },
  'coordinates.geodesic_inverse': { start: null, end: null },
})
const inputs = computed(() => drafts[action.value])
const definition = computed(() => definitions[action.value])
const result = ref(null), pending = ref(false), error = ref(''), pickSlot = ref(null)
let revision = 0
function clearResult() { revision++; result.value = null; pending.value = false; error.value = '' }
watch(inputs, clearResult, { deep: true })
watch(action, () => { pickSlot.value = null })
watch(() => props.active, () => { clearResult(); pickSlot.value = null })
watch(() => props.busy, value => { if (value) clearResult() })
onBeforeUnmount(clearResult)
async function calculate() {
  clearResult(); pickSlot.value = null; pending.value = true
  const current = revision
  try {
    const output = await request('/coordinates' + definition.value.path, 'POST', inputs.value)
    if (current === revision) result.value = output
  } catch (failure) { if (current === revision) error.value = failure.message }
  finally { if (current === revision) pending.value = false }
}
function selectOnMap(selection) {
  if (!pickSlot.value) return false
  let reference = selection.reference
  if (!reference) {
    const kind = { fixes: 'fix', navaids: 'navaid', obstacles: 'obstacle', airport: 'airport' }[selection.dataset]
    if (kind) reference = kind === 'airport' ? { kind, role: 'arp' } : { kind, id: selection.id }
  }
  if (!reference) { error.value = '请选择点位；跑道位置请在下拉框选择方向与位置。'; return true }
  if (reference.kind === 'chart_point' && reference.chart_id !== props.chartId) { error.value = '请选择本图用点。'; return true }
  inputs.value[pickSlot.value] = reference; pickSlot.value = null
  return true
}
const resultPosition = computed(() => result.value?.position || result.value?.end)
defineExpose({ selectOnMap, picking: pickSlot, cancelPick: () => { pickSlot.value = null } })
</script>
<template>
  <section class="coordinate-tool" aria-label="坐标转换工具">
    <div class="task-context"><button aria-label="返回工具目录" @click="$emit('back')"><UiIcon name="back" />工具箱</button></div>
    <form @submit.prevent="calculate">
      <div class="coordinate-body">
        <fieldset :disabled="busy">
          <label>计算方式<select v-model="action"><option v-for="item in actions" :key="item.method_id" :value="item.method_id">{{ item.label }}</option></select></label>
          <CoordinatePosition v-for="(label, slot) in definition.slots" :key="action + slot" v-model="inputs[slot]" :label="label" :project="project" :chart-id="chartId" :picking="pickSlot === slot"
            @update:model-value="pickSlot = null" @pick="pickSlot = pickSlot === slot ? null : slot" />
          <div v-if="pickSlot" class="pick-status" role="status">选取{{ definition.slots[pickSlot] }}<button type="button" @click="pickSlot = null">取消</button></div>
          <template v-if="action === 'coordinates.projection_inverse'">
            <label>东坐标 E (m)<input v-model.number="inputs.east_m" type="number" step="any" required /></label>
            <label>北坐标 N (m)<input v-model.number="inputs.north_m" type="number" step="any" required /></label>
          </template>
          <template v-if="action === 'coordinates.geodesic_direct'">
            <label>真方位 (°)<input v-model.number="inputs.true_bearing_deg" type="number" step="any" min="0" required /></label>
            <label>椭球面距离 (m)<input v-model.number="inputs.distance_m" type="number" step="any" min="0" required /></label>
          </template>
        </fieldset>
        <p v-if="error" role="alert" class="error-message">{{ error }}</p>
        <dl v-if="result" class="coordinate-result" aria-label="坐标计算结果">
          <template v-if="result.xy">
            <div><dt>投影</dt><dd>CGCS2000 · CM{{ result.frame.central_meridian_deg }}E</dd></div>
            <div><dt>东坐标 E</dt><dd>{{ result.xy[0].toFixed(3) }} m</dd></div>
            <div><dt>北坐标 N</dt><dd>{{ result.xy[1].toFixed(3) }} m</dd></div>
          </template>
          <template v-else>
            <div><dt>真方位</dt><dd>{{ result.true_bearing_deg === null ? '无方向（重合点）' : result.true_bearing_deg.toFixed(6) + '°' }}</dd></div>
            <div><dt>椭球面距离</dt><dd>{{ result.distance_m.toFixed(3) }} m</dd></div>
          </template>
          <div><dt>{{ result.xy ? '纬度' : '终点纬度' }}</dt><dd>{{ resultPosition.latitude_deg.toFixed(9) }}°</dd></div>
          <div><dt>{{ result.xy ? '经度' : '终点经度' }}</dt><dd>{{ resultPosition.longitude_deg.toFixed(9) }}°</dd></div>
        </dl>
      </div>
      <footer class="nominal-actions"><button class="primary" :disabled="busy || pending">{{ pending ? '计算中…' : '计算' }}</button></footer>
    </form>
  </section>
</template>
<style scoped>
.coordinate-tool, form { min-height: 0; display: flex; flex-direction: column; flex: 1; }
.coordinate-body { padding: 8px 10px; overflow: auto; flex: 1; }
fieldset { margin: 0; padding: 0; border: 0; min-width: 0; }
label { display: grid; gap: 4px; margin-bottom: 8px; font-size: 12px; }
input, select { width: 100%; min-width: 0; box-sizing: border-box; }
.coordinate-result { display: block; margin: 0; padding-top: 6px; border-top: 1px solid var(--line); font-size: 12px; }
.coordinate-result div { display: flex; justify-content: space-between; gap: 10px; padding: 3px 0; }
.coordinate-result dd { margin: 0; font-variant-numeric: tabular-nums; }
</style>
