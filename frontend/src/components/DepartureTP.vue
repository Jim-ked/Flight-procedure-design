<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { request } from '../api'
import UiIcon from './UiIcon.vue'

const props = defineProps({ project: Object, busy: Boolean, chartId: String, adopt: Function, editing: Object })
const emit = defineEmits(['busy', 'preview', 'locate', 'back'])
const runway = ref(''), altitude = ref(null), pdg = ref(null)
const adopted = ref(false)
const pointId = ref(props.editing?.pointId ?? null)
const result = ref(null), error = ref('')
let mounted = true, calculating = false
const choices = computed(() => props.project.datasets.runways.flatMap(r => r.directions.map(d => ({
  value: JSON.stringify({ kind: 'runway', id: r.id, direction_id: d.id, role: 'der' }),
  label: `${r.name} · ${d.designator}`,
  der: r.positions.find(p => p.id === d.departure_end_id), bearing: d.true_bearing_deg,
}))))
const selected = computed(() => choices.value.find(c => c.value === runway.value))
function clearResult() { adopted.value = false; result.value = null; error.value = ''; emit('preview', null) }
watch([runway, altitude, pdg], clearResult)
onMounted(async () => {
  try {
    if (props.editing) {
      const saved = props.editing.result
      runway.value = JSON.stringify(saved.inputs.der); altitude.value = saved.inputs.turn_altitude_m; pdg.value = saved.inputs.pdg_percent
      await nextTick()
      result.value = saved; adopted.value = true; emit('preview', saved)
      return
    }
    const defaults = await request('/key-positions/departure-tp/defaults')
    if (mounted) pdg.value = defaults.pdg_percent
  } catch (failure) { if (mounted) error.value = failure.message }
})
onBeforeUnmount(() => {
  mounted = false; emit('preview', null)
  if (calculating) emit('busy', false)
})
async function calculate(event) {
  const apply = event.submitter.value === 'adopt'
  clearResult(); calculating = true; emit('busy', true)
  try {
    const inputs = {
      der: JSON.parse(runway.value), turn_altitude_m: altitude.value, pdg_percent: pdg.value,
    }
    const output = apply ? await props.adopt(inputs, pointId.value) : await request('/key-positions/departure-tp/preview', 'POST', inputs)
    if (!mounted) return
    if (apply) { pointId.value = output.point.id; adopted.value = true; return }
    result.value = output
    emit('preview', output)
  } catch (failure) { if (mounted) error.value = failure.message }
  finally { calculating = false; if (mounted) emit('busy', false) }
}
</script>

<template>
  <section class="tp-tool" aria-label="常规离场 TP 工具">
    <div class="task-context"><button aria-label="返回工具目录" @click="$emit('back')"><UiIcon name="back" /></button><strong>常规离场 TP</strong><span class="toolbar-end">{{ pointId ? '编辑' : '新建' }}</span></div>
    <form @submit.prevent="calculate">
      <div class="tp-body">
        <fieldset :disabled="busy">
          <label>跑道方向<select v-model="runway" required>
            <option value="" disabled>选择跑道方向</option>
            <option v-for="item in choices" :key="item.value" :value="item.value">{{ item.label }}</option>
          </select></label>
          <dl v-if="selected" class="tp-values">
            <div><dt>DER 标高</dt><dd>{{ selected.der.elevation_m ?? '未填写' }} m</dd></div>
            <div><dt>跑道真方位</dt><dd>{{ selected.bearing }}°</dd></div>
          </dl>
          <label>目标转弯标高 (m)<input v-model.number="altitude" type="number" step="any" required /></label>
          <label>PDG (%)<input v-model.number="pdg" type="number" step="any" required /></label>
        </fieldset>
        <p v-if="error" role="alert" class="error-message">{{ error }}</p>
        <dl v-if="result" class="tp-values tp-result" aria-label="TP 计算结果">
          <div><dt>距 DER</dt><dd>{{ result.distance_m.toFixed(2) }} m</dd></div>
          <div><dt>TP 纬度</dt><dd>{{ result.position.latitude_deg.toFixed(8) }}°</dd></div>
          <div><dt>TP 经度</dt><dd>{{ result.position.longitude_deg.toFixed(8) }}°</dd></div>
        </dl>
      </div>
      <footer class="nominal-actions">
        <button type="button" :disabled="!result || busy" @click="$emit('locate')">定位 TP</button>
        <button v-if="chartId" type="submit" value="adopt" :disabled="busy || adopted || !runway || altitude === null || pdg === null">{{ adopted ? '已采用' : pointId ? '更新本图 TP' : '采用到本图' }}</button>
        <button type="submit" class="primary" :disabled="busy || !runway || altitude === null || pdg === null">{{ busy ? '计算中…' : '计算' }}</button>
      </footer>
    </form>
  </section>
</template>

<style scoped>
.tp-tool, form { min-height: 0; display: flex; flex-direction: column; flex: 1; }
.tp-body { padding: 8px 10px; overflow: auto; flex: 1; }
fieldset { margin: 0; padding: 0; border: 0; min-width: 0; }
label { display: grid; gap: 4px; margin-bottom: 8px; font-size: 12px; }
input, select { width: 100%; min-width: 0; box-sizing: border-box; }
.tp-values { display: block; margin: 0 0 8px; font-size: 12px; }
.tp-values div { display: flex; justify-content: space-between; gap: 12px; padding: 2px 0; }
.tp-values dd { margin: 0; font-variant-numeric: tabular-nums; }
.tp-result { border-top: 1px solid var(--line); padding-top: 6px; }
</style>
