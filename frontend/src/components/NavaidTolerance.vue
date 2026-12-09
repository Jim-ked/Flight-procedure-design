<script setup>
import { computed, ref, watch } from 'vue'
import { positionLabel } from '../display'
import PositionPicker from './PositionPicker.vue'
import UiIcon from './UiIcon.vue'

const props = defineProps({ project: Object, chartId: String, active: Boolean, busy: Boolean,
  previewResult: Object, pending: Boolean, error: String })
const emit = defineEmits(['back', 'preview', 'locate'])
const stationId = ref(''), target = ref(null), guidance = ref(null)
const pickSlot = ref(null), pickError = ref('')
const stations = computed(() => props.project.datasets.navaids.filter(n => ['VOR', 'VOR/DME'].includes(n.facility_type)))
const inputs = computed(() => ({ station: stationId.value ? { kind: 'navaid', id: stationId.value } : null,
  target: target.value, provides_track_guidance: guidance.value }))
watch([stationId, target, guidance], () => { pickSlot.value = null; pickError.value = '' })
watch(() => props.active, () => { pickSlot.value = null; pickError.value = '' })

function selectOnMap(selection) {
  if (!pickSlot.value) return false
  if (pickSlot.value === 'station') {
    if (selection.dataset !== 'navaids' || !stations.value.some(n => n.id === selection.id)) {
      pickError.value = '请选择 VOR 或 VOR/DME 导航台。'
      return true
    }
    stationId.value = selection.id
  } else {
    let reference = selection.reference
    if (!reference) {
      const kind = { fixes: 'fix', navaids: 'navaid', obstacles: 'obstacle', airport: 'airport' }[selection.dataset]
      if (kind) reference = kind === 'airport' ? { kind, role: 'arp' } : { kind, id: selection.id }
    }
    if (!reference) { pickError.value = '请选择点位；跑道位置请在下拉框选择。'; return true }
    if (reference.kind === 'chart_point' && reference.chart_id !== props.chartId) { pickError.value = '请选择本图用点。'; return true }
    target.value = reference
  }
  pickSlot.value = null; pickError.value = ''
  return true
}
function preview() { pickSlot.value = null; pickError.value = ''; emit('preview') }
defineExpose({ inputs, selectOnMap, picking: pickSlot, cancelPick: () => { pickSlot.value = null } })
</script>

<template>
  <section class="tolerance-tool" aria-label="导航设施定位容差工具">
    <div class="task-context"><button aria-label="返回工具目录" @click="$emit('back')"><UiIcon name="back" /></button><strong>VOR 单台角容差</strong></div>
    <form @submit.prevent="preview">
      <div class="tolerance-body">
        <fieldset :disabled="busy">
          <label class="position-field">导航台<span class="position-input">
            <select v-model="stationId" aria-label="导航台" required>
              <option value="" disabled>选择 VOR 导航台</option>
              <option v-for="station in stations" :key="station.id" :value="station.id">{{ positionLabel(project, { kind: 'navaid', id: station.id }) }}</option>
            </select>
            <button type="button" class="pick-button" aria-label="图面选取导航台" :aria-pressed="pickSlot === 'station'" @click="pickSlot = pickSlot === 'station' ? null : 'station'">⌖</button>
          </span></label>
          <PositionPicker v-model="target" label="目标位置" :project="project" :chart-id="chartId" :picking="pickSlot === 'target'" @pick="pickSlot = pickSlot === 'target' ? null : 'target'" />
          <label class="position-field">航迹引导<select v-model="guidance" aria-label="航迹引导" required>
            <option :value="null" disabled>选择引导用途</option>
            <option :value="true">提供航迹引导</option><option :value="false">不提供航迹引导</option>
          </select></label>
          <div v-if="pickSlot" class="pick-status" role="status">选取{{ pickSlot === 'station' ? '导航台' : '目标位置' }}<button type="button" @click="pickSlot = null">取消</button></div>
        </fieldset>
        <p v-if="pickError || error" role="alert" class="error-message">{{ pickError || error }}</p>
        <dl v-if="previewResult" class="tolerance-result" aria-label="角容差预览结果">
          <div><dt>系统使用精度</dt><dd>±{{ previewResult.system_accuracy_deg }}°</dd></div>
          <div><dt>格网距离</dt><dd>{{ previewResult.grid_distance_m.toFixed(2) }} m</dd></div>
        </dl>
      </div>
      <footer class="nominal-actions">
        <button type="button" :disabled="!previewResult || busy" @click="$emit('locate')">定位预览</button>
        <button type="submit" class="primary" :disabled="busy || pending || !stationId || !target || guidance === null">{{ pending ? '预览中…' : '预览' }}</button>
      </footer>
    </form>
  </section>
</template>

<style scoped>
.tolerance-tool, form { min-height: 0; display: flex; flex-direction: column; flex: 1; }
.tolerance-body { padding: 10px; overflow: auto; flex: 1; }
fieldset { margin: 0; padding: 0; border: 0; min-width: 0; }
select { width: 100%; min-width: 0; box-sizing: border-box; }
.tolerance-result { display: block; margin: 8px 0 0; padding-top: 6px; border-top: 1px solid var(--line); font-size: 12px; }
.tolerance-result div { display: flex; justify-content: space-between; gap: 10px; padding: 3px 0; }
.tolerance-result dd { margin: 0; font-variant-numeric: tabular-nums; }
</style>
