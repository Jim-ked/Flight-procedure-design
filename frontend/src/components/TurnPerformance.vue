<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { request } from '../api'

const mode = ref('turn')
const speedUnit = ref('kt')
const lengthUnit = ref('m')
const withWind = ref(false)
const inputs = reactive({ ias_kt: null, altitude_m: null, isa_deviation_c: null, bank_deg: null, wind_kt: null })
const busy = ref(false)
const error = ref('')
const fieldErrors = ref({})
const result = ref(null)
const speedFactor = computed(() => speedUnit.value === 'kt' ? 1 : 1.852)
const lengthFactor = computed(() => lengthUnit.value === 'm' ? 1 : 1 / 0.3048)
const speedLabel = computed(() => speedUnit.value === 'kt' ? 'kt' : 'km/h')
const body = computed(() => {
  const values = { ias_kt: inputs.ias_kt, altitude_m: inputs.altitude_m, isa_deviation_c: inputs.isa_deviation_c }
  if (mode.value === 'turn') {
    values.bank_deg = inputs.bank_deg
    values.wind_kt = withWind.value ? inputs.wind_kt : null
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
  inputs[key] = text === '' ? null : Number(text) / factor
  fieldErrors.value = {}
  error.value = ''
}

watch([mode, withWind], () => { error.value = ''; fieldErrors.value = {} })

async function calculate() {
  busy.value = true
  error.value = ''
  fieldErrors.value = {}
  const submitted = { ...body.value }
  const submittedMode = mode.value
  try {
    const values = await request(`/performance/${submittedMode}`, 'POST', submitted)
    result.value = { mode: submittedMode, inputs: submitted, values }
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
  <section class="workspace-view performance-view" aria-label="空速与转弯工具">
    <header class="view-heading"><div><p class="eyebrow">基础计算</p><h1>空速与转弯</h1></div>
      <span class="tag">风标恢复模型</span></header>
    <div class="performance-body">
      <form class="performance-form" @submit.prevent="calculate">
        <div class="performance-inputs">
          <fieldset :disabled="busy">
            <div class="segmented">
              <label><input v-model="mode" type="radio" name="performance-mode" value="turn" />转弯性能</label>
              <label><input v-model="mode" type="radio" name="performance-mode" value="tas" />仅真空速</label>
            </div>
            <div class="form-row units-row">
              <label>速度单位<select v-model="speedUnit"><option value="kt">kt</option><option value="kmh">km/h</option></select></label>
              <label>高度 / 距离单位<select v-model="lengthUnit"><option value="m">m</option><option value="ft">ft</option></select></label>
            </div>
            <div class="performance-fields">
              <label class="performance-field">指示空速 IAS ({{ speedLabel }})
                <input :value="displayInput(inputs.ias_kt, speedFactor)" type="number" step="any" min="0" required
                  @input="edit('ias_kt', $event.target.value, speedFactor)" />
                <span v-if="fieldErrors.ias_kt" class="field-error">{{ fieldErrors.ias_kt }}</span>
              </label>
              <label class="performance-field">计算高度 ({{ lengthUnit }})
                <input :value="displayInput(inputs.altitude_m, lengthFactor)" type="number" step="any" required
                  @input="edit('altitude_m', $event.target.value, lengthFactor)" />
                <span v-if="fieldErrors.altitude_m" class="field-error">{{ fieldErrors.altitude_m }}</span>
              </label>
              <label class="performance-field">ISA 温差 (°C)
                <input :value="displayInput(inputs.isa_deviation_c)" type="number" step="any" required
                  @input="edit('isa_deviation_c', $event.target.value)" />
                <span v-if="fieldErrors.isa_deviation_c" class="field-error">{{ fieldErrors.isa_deviation_c }}</span>
              </label>
              <template v-if="mode === 'turn'">
                <label class="performance-field">坡度角 (°)
                  <input :value="displayInput(inputs.bank_deg)" type="number" step="any" min="0" max="90" required
                    @input="edit('bank_deg', $event.target.value)" />
                  <span v-if="fieldErrors.bank_deg" class="field-error">{{ fieldErrors.bank_deg }}</span>
                </label>
                <label class="wind-toggle"><input v-model="withWind" type="checkbox" />计算风参数</label>
                <label v-if="withWind" class="performance-field wind-input">风速 ({{ speedLabel }})
                  <input :value="displayInput(inputs.wind_kt, speedFactor)" type="number" step="any" min="0" required
                    @input="edit('wind_kt', $event.target.value, speedFactor)" />
                  <span v-if="fieldErrors.wind_kt" class="field-error">{{ fieldErrors.wind_kt }}</span>
                </label>
              </template>
            </div>
          </fieldset>
        </div>
        <footer class="performance-actions"><span class="muted" aria-live="polite">{{ status }}</span>
          <button type="submit" class="primary" :disabled="busy">{{ busy ? '计算中…' : '计算' }}</button></footer>
      </form>
      <div class="performance-output">
        <div class="result-heading"><h2>{{ result?.mode === 'tas' ? '真空速结果' : '计算结果' }}</h2>
          <span v-if="result" class="tag" :class="{ stale: !current }">{{ current ? '当前输入' : '上次计算' }}</span></div>
        <p v-if="error" class="error-message" role="alert">{{ error }}</p>
        <template v-if="result">
          <p v-if="result.mode === 'turn'" class="result-rule">转弯率上限 3°/s<span v-if="result.values.rate_limited"> · 已限幅</span></p>
          <table class="result-table" aria-label="计算结果"><tbody>
            <tr v-for="[label, value, unit, decimals] in rows" :key="label">
              <th scope="row">{{ label }}</th><td>{{ value.toFixed(decimals) }}</td><td>{{ unit }}</td>
            </tr>
          </tbody></table>
          <details class="calculation-inputs"><summary>本次结果使用的输入</summary>
            <dl>
              <dt>IAS (kt)</dt><dd>{{ displayInput(result.inputs.ias_kt) }}</dd>
              <dt>高度 (m)</dt><dd>{{ displayInput(result.inputs.altitude_m) }}</dd>
              <dt>ISA 温差 (°C)</dt><dd>{{ result.inputs.isa_deviation_c }}</dd>
              <template v-if="result.mode === 'turn'"><dt>坡度角 (°)</dt><dd>{{ result.inputs.bank_deg }}</dd>
                <dt>风速 (kt)</dt><dd>{{ result.inputs.wind_kt === null ? '未参与计算' : displayInput(result.inputs.wind_kt) }}</dd></template>
            </dl>
          </details>
        </template>
        <p v-else class="empty">尚未计算</p>
      </div>
    </div>
  </section>
</template>
