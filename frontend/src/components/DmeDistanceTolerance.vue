<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { request } from '../api'
import { positionLabel } from '../display'

const props = defineProps({ project: Object, active: Boolean, busy: Boolean })
const stationId = ref(''), slantRangeM = ref(null), unit = ref('NM')
const correctSlant = ref(false), aircraftAltitude = ref(null)
const picking = ref(false), pending = ref(false), error = ref(''), result = ref(null)
const stations = computed(() => props.project.datasets.navaids.filter(n => ['DME', 'VOR/DME'].includes(n.facility_type)))
const station = computed(() => stations.value.find(n => n.id === stationId.value))
const factor = computed(() => unit.value === 'NM' ? 1852 : 1)
const displayedRange = computed({
  get: () => slantRangeM.value === null ? '' : slantRangeM.value / factor.value,
  set: value => { slantRangeM.value = typeof value === 'number' ? value * factor.value : null },
})
const inputs = computed(() => ({ station: { kind: 'navaid', id: stationId.value }, slant_range_m: slantRangeM.value,
  ...(correctSlant.value ? { aircraft_altitude_m: aircraftAltitude.value } : {}),
}))
let revision = 0
function clearResult() { revision++; result.value = null; pending.value = false; error.value = '' }
watch(inputs, clearResult, { deep: true })
watch(stationId, () => { picking.value = false })
watch(() => props.active, () => { clearResult(); picking.value = false })
watch(() => props.busy, value => { if (value) clearResult() })
onBeforeUnmount(clearResult)

async function calculate() {
  clearResult(); picking.value = false; pending.value = true
  const current = revision
  try {
    const method = correctSlant.value ? 'dme-slant-correction' : 'dme-distance'
    const output = await request(`/navaid-tolerances/${method}/calculate`, 'POST', inputs.value)
    if (current === revision) result.value = output
  } catch (failure) { if (current === revision) error.value = failure.message }
  finally { if (current === revision) pending.value = false }
}
function selectOnMap(selection) {
  if (!picking.value) return false
  if (selection.dataset !== 'navaids' || !stations.value.some(n => n.id === selection.id)) {
    error.value = '请选择 DME 或 VOR/DME 导航台。'
    return true
  }
  stationId.value = selection.id; picking.value = false; error.value = ''
  return true
}
defineExpose({ selectOnMap, picking, cancelPick: () => { picking.value = false } })
</script>

<template>
  <form @submit.prevent="calculate">
    <div class="dme-body">
      <fieldset :disabled="busy">
        <label class="position-field">导航台<span class="position-input">
          <select v-model="stationId" aria-label="导航台" required>
            <option value="" disabled>选择 DME 导航台</option>
            <option v-for="station in stations" :key="station.id" :value="station.id">{{ positionLabel(project, { kind: 'navaid', id: station.id }) }}</option>
          </select>
          <button type="button" class="pick-button" aria-label="图面选取导航台" :aria-pressed="picking" @click="picking = !picking">⌖</button>
        </span></label>
        <label class="position-field">DME 斜距<span class="range-input">
          <input v-model.number="displayedRange" aria-label="DME 斜距" type="number" step="any" min="0" required />
          <select v-model="unit" aria-label="距离单位"><option>NM</option><option>m</option></select>
        </span></label>
        <label class="correction-option"><input v-model="correctSlant" type="checkbox" />斜距改正</label>
        <template v-if="correctSlant">
          <label class="position-field">高度 (m)<input v-model.number="aircraftAltitude" aria-label="航空器高度 (m)" title="与 DME 天线标高使用同一垂直基准的绝对高度" type="number" step="any" required /></label>
          <div class="antenna-elevation"><span>DME 天线标高</span><output aria-label="DME 天线标高">{{ station?.dme_antenna_elevation_m == null ? '未填写' : station.dme_antenna_elevation_m + ' m' }}</output></div>
        </template>
        <div v-if="picking" class="pick-status" role="status">选取导航台<button type="button" @click="picking = false">取消</button></div>
      </fieldset>
      <p v-if="error" role="alert" class="error-message">{{ error }}</p>
      <dl v-if="result" class="dme-result" aria-label="DME 容差结果">
        <div><dt>计算斜距</dt><dd>{{ result.inputs.slant_range_m.toFixed(3) }} m</dd></div>
        <div><dt>斜距容差</dt><dd>±{{ result.result.tolerance_m.toFixed(3) }} m</dd></div>
        <template v-if="result.correction">
          <div><dt>高度差</dt><dd>{{ result.correction.height_difference_m.toFixed(3) }} m</dd></div>
          <div><dt>水平距离</dt><dd>{{ result.correction.horizontal_range_m.toFixed(3) }} m</dd></div>
          <div><dt>斜距改正量</dt><dd>{{ result.correction.correction_m.toFixed(3) }} m</dd></div>
        </template>
      </dl>
    </div>
    <footer class="nominal-actions"><button class="primary" :disabled="busy || pending || !stationId || !(slantRangeM > 0) || (correctSlant && typeof aircraftAltitude !== 'number')">{{ pending ? '计算中…' : '计算' }}</button></footer>
  </form>
</template>

<style scoped>
form { min-height: 0; display: flex; flex-direction: column; flex: 1; }
.dme-body { padding: 10px; overflow: auto; flex: 1; }
fieldset { margin: 0; padding: 0; border: 0; min-width: 0; }
.range-input { display: grid; grid-template-columns: minmax(0, 1fr) 64px; gap: 5px; }
.correction-option { display: flex; align-items: center; gap: 6px; margin: 10px 0; }
.antenna-elevation { display: flex; justify-content: space-between; gap: 10px; font-size: 12px; color: var(--muted); }
.dme-result { display: block; margin: 8px 0 0; padding-top: 6px; border-top: 1px solid var(--line); font-size: 12px; }
.dme-result div { display: flex; justify-content: space-between; gap: 10px; padding: 3px 0; }
.dme-result dd { margin: 0; font-variant-numeric: tabular-nums; }
</style>
