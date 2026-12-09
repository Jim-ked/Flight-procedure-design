<script setup>
import PositionPicker from './PositionPicker.vue'
const props = defineProps({ modelValue: Object, label: String, project: Object, chartId: String, picking: Boolean })
const emit = defineEmits(['update:modelValue', 'pick'])
function mode(value) {
  emit('update:modelValue', value === 'coordinate' ? { kind: 'coordinate', latitude_deg: null, longitude_deg: null } : null)
}
function coordinate(key, event) {
  emit('update:modelValue', { ...props.modelValue, [key]: event.target.value === '' ? null : Number(event.target.value) })
}
</script>
<template>
  <div class="coordinate-position">
    <label>{{ label }}输入方式<select :value="modelValue?.kind === 'coordinate' ? 'coordinate' : 'reference'" @change="mode($event.target.value)">
      <option value="reference">选择位置</option><option value="coordinate">输入经纬度</option>
    </select></label>
    <div v-if="modelValue?.kind === 'coordinate'" class="coordinate-pair">
      <label>纬度 (°)<input :aria-label="label + '纬度 (°)'" :value="modelValue.latitude_deg" type="number" step="any" min="-90" max="90" required @input="coordinate('latitude_deg', $event)" /></label>
      <label>经度 (°)<input :aria-label="label + '经度 (°)'" :value="modelValue.longitude_deg" type="number" step="any" min="-180" max="180" required @input="coordinate('longitude_deg', $event)" /></label>
    </div>
    <PositionPicker v-else :label="label" :project="project" :chart-id="chartId" :model-value="modelValue" :picking="picking"
      @update:model-value="emit('update:modelValue', $event)" @pick="emit('pick')" />
  </div>
</template>
<style scoped>
.coordinate-position { border-top: 1px solid var(--line); padding-top: 8px; }
label { display: grid; gap: 4px; margin-bottom: 8px; font-size: 12px; }
input, select { width: 100%; min-width: 0; box-sizing: border-box; }
.coordinate-pair { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
</style>
