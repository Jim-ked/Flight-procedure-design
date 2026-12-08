<script setup>
import { computed, ref, watch } from 'vue'
import { request } from '../api'

const props = defineProps({ inputs: Object, drawingBusy: Boolean })
const emit = defineEmits(['edit'])
const mode = ref('turn')
const resultOpen = ref(false)
const speedUnit = ref('kt')
const lengthUnit = ref('m')
const withWind = ref(false)
const busy = ref(false)
const error = ref('')
const fieldErrors = ref({})
const result = ref(null)
const speedFactor = computed(() => speedUnit.value === 'kt' ? 1 : 1.852)
const lengthFactor = computed(() => lengthUnit.value === 'm' ? 1 : 1 / 0.3048)
const speedLabel = computed(() => speedUnit.value === 'kt' ? 'kt' : 'km/h')
const body = computed(() => {
  const values = { ias_kt: props.inputs.ias_kt, altitude_m: props.inputs.altitude_m, isa_deviation_c: props.inputs.isa_deviation_c }
  if (mode.value === 'turn') {
    values.bank_deg = props.inputs.bank_deg
    values.wind_kt = withWind.value ? props.inputs.wind_kt : null
  }
  return values
})
const current = computed(() => result.value?.mode === mode.value &&
  Object.entries(body.value).every(([key, value]) => result.value.inputs[key] === value))
const status = computed(() => busy.value ? '计算中…' : error.value ? '计算失败' :
  result.value ? (current.value ? '已更新' : '待更新') : '未计算')
const rows = computed(() => {
  if (!result.value) return []
  const data = result.value.values
  const entries = [
    ['真空速 TAS', data.tas_kt * speedFactor.value, speedLabel.value, 2],
    ['换算系数 K', data.k, '', 4],
  ]
  if (result.value.mode === 'turn') {
    entries.push(['转弯率', data.rate_deg_s, '°/s', 3], ['转弯半径', data.radius_m * lengthFactor.value, lengthUnit.value, 2])
    if (data.rate_limited) entries.push(['限幅前转弯率', data.uncapped_rate_deg_s, '°/s', 3])
    if (data.wind) entries.push(
      ['偏流角', data.wind.drift_deg, '°', 2],
      ['风位移参数 Rw', data.wind.wind_radius_m * lengthFactor.value, lengthUnit.value, 2],
      ['每度风位移', data.wind.displacement_per_deg_m * lengthFactor.value, `${lengthUnit.value}/°`, 2],
      ['90° 风位移', data.wind.displacement_90_deg_m * lengthFactor.value, lengthUnit.value, 2],
      ['6 秒飞行距离 C6', data.wind.c6_distance_m * lengthFactor.value, lengthUnit.value, 2],
    )
  }
  return entries
})

function displayInput(value, factor = 1) {
  return value === null ? '' : Number((value * factor).toPrecision(12)).toString()
}

function edit(key, text, factor = 1) {
  emit('edit', key, text === '' ? null : Number(text) / factor)
  fieldErrors.value = {}
  error.value = ''
}

watch([mode, withWind, () => props.inputs], () => { error.value = ''; fieldErrors.value = {} })

async function calculate() {
  busy.value = true
  error.value = ''
  fieldErrors.value = {}
  const submitted = { ...body.value }
  const submittedMode = mode.value
  try {
    const values = await request(`/performance/${submittedMode}`, 'POST', submitted)
    result.value = { mode: submittedMode, inputs: submitted, values }
    resultOpen.value = true
  } catch (failure) {
    if (Array.isArray(failure.detail)) {
      const messages = { greater_than: '须大于 0', less_than: '须小于 90', greater_than_equal: '不得小于 0' }
      for (const issue of failure.detail) fieldErrors.value[issue.loc.at(-1)] = messages[issue.type] ?? issue.msg
      error.value = '请检查输入项'
    } else error.value = failure.message
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <section class="shared-performance" aria-label="转弯参数">
    <details open class="tool-section"><summary>转弯参数</summary>
      <fieldset :disabled="busy || drawingBusy">
        <details class="unit-settings"><summary>单位 · {{ speedLabel }} / {{ lengthUnit }}</summary>
          <div class="form-row units-row">
            <label>速度单位<select v-model="speedUnit"><option value="kt">kt</option><option value="kmh">km/h</option></select></label>
            <label>高度 / 距离单位<select v-model="lengthUnit"><option value="m">m</option><option value="ft">ft</option></select></label>
          </div>
        </details>
        <div class="performance-fields">
          <label v-for="field in [
            { key: 'ias_kt', label: '指示空速 IAS (' + speedLabel + ')', factor: speedFactor, min: 0 },
            { key: 'altitude_m', label: '计算高度 (' + lengthUnit + ')', factor: lengthFactor },
            { key: 'isa_deviation_c', label: 'ISA 温差 (°C)', factor: 1 },
            { key: 'bank_deg', label: '坡度角 (°)', factor: 1, min: 0, max: 90 },
            { key: 'wind_kt', label: '风速 (' + speedLabel + ')', factor: speedFactor, min: 0 },
          ]" :key="field.key" class="performance-field">{{ field.label }}
            <input :value="displayInput(inputs[field.key], field.factor)" type="number" step="any" :min="field.min" :max="field.max"
              @input="edit(field.key, $event.target.value, field.factor)" />
            <span v-if="fieldErrors[field.key]" class="field-error">{{ fieldErrors[field.key] }}</span>
          </label>
        </div>
        <div class="calculate-row">
          <select v-model="mode" aria-label="计算项目"><option value="turn">转弯性能</option><option value="tas">仅真空速</option></select>
          <label v-if="mode === 'turn'"><input v-model="withWind" type="checkbox" />计算风参数</label>
          <button :disabled="busy || drawingBusy" @click="calculate">计算</button>
        </div>
      </fieldset>
      <p v-if="error" class="error-message" role="alert">{{ error }}</p>
      <details v-if="result" class="performance-output" :open="resultOpen" @toggle="resultOpen = $event.target.open">
        <summary>{{ result.mode === 'tas' ? '真空速结果' : '计算结果' }}<span class="tag"><span>{{ status }}</span> · <span>{{ current ? '当前输入' : '上次计算' }}</span></span></summary>
        <table class="result-table" aria-label="计算结果"><tbody>
          <tr v-for="[label, value, unit, decimals] in rows" :key="label"><th scope="row">{{ label }}</th><td>{{ value.toFixed(decimals) }}</td><td>{{ unit }}</td></tr>
        </tbody></table>
      </details>
    </details>
  </section>
</template>
