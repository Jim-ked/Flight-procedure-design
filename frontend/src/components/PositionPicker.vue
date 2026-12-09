<script setup>
import { computed } from 'vue'
import { positionLabel, positionXY, runwayRoles } from '../display'

const props = defineProps({ project: Object, scene: Object, chartId: String, modelValue: Object, label: String, picking: Boolean, help: String })
const emit = defineEmits(['update:modelValue', 'pick'])
const xy = computed(() => props.scene && props.modelValue ? positionXY(props.project, props.scene, props.modelValue) : null)
const groups = computed(() => {
  const data = props.project.datasets
  const group = (name, references) => ({ name, options: references.map(value => ({ value, label: positionLabel(props.project, value) })) })
  const chart = props.project.charts.find(c => c.id === props.chartId)
  return [
    ...(chart ? [group('本图用点', chart.points.map(p => ({ kind: 'chart_point', chart_id: chart.id, point_id: p.id })))] : []),
    group('定位点', data.fixes.map(row => ({ kind: 'fix', id: row.id }))),
    group('导航台', data.navaids.map(row => ({ kind: 'navaid', id: row.id }))),
    group('跑道位置', data.runways.flatMap(runway => runway.directions.flatMap(direction =>
      Object.keys(runwayRoles).map(role => ({ kind: 'runway', id: runway.id, direction_id: direction.id, role }))))),
    group('机场', [{ kind: 'airport', role: 'arp' }]),
    group('障碍物', data.obstacles.map(row => ({ kind: 'obstacle', id: row.id }))),
  ]
})
</script>

<template>
  <label class="position-field" :title="help">{{ label }}
    <span class="position-input">
      <select :aria-label="label" :value="modelValue ? JSON.stringify(modelValue) : ''" required
        @change="emit('update:modelValue', JSON.parse($event.target.value))">
        <option value="" disabled>选择点位</option>
        <option v-if="modelValue?.kind === 'grid_point'" :value="JSON.stringify(modelValue)">{{ positionLabel(project, modelValue) }}</option>
        <optgroup v-for="group in groups" :key="group.name" :label="group.name">
          <option v-for="option in group.options" :key="JSON.stringify(option.value)" :value="JSON.stringify(option.value)">{{ option.label }}</option>
        </optgroup>
      </select>
      <button type="button" class="pick-button" :aria-label="`图面选取${label}`" :aria-pressed="picking" @click="emit('pick')">⌖</button>
    </span>
    <output v-if="xy" class="position-xy" :aria-label="label + ' XY'">X {{ xy[0].toFixed(2) }} · Y {{ xy[1].toFixed(2) }} m</output>
  </label>
</template>

<style scoped>
.position-xy { grid-column: 2; font-size: 11px; color: #536677; font-variant-numeric: tabular-nums; white-space: nowrap; }
</style>
