<script setup>
import { computed } from 'vue'
import UiIcon from './UiIcon.vue'
import { vorLabel } from '../display'
const props = defineProps({ project: Object, owner: String, chartId: String, selection: Object, busy: Boolean })
defineEmits(['open'])
const objects = computed(() => [
  ...[
    ...props.project.nominal_turns.map(item => ({ ...item, label: item.inputs.name, kind: 'nominal', dataset: 'nominal_turns', type: '标称航迹' })),
    ...props.project.wind_spirals.map(item => ({ ...item, label: item.inputs.name, kind: 'spiral', dataset: 'wind_spirals', type: '风螺旋' })),
  ].filter(item => (props.owner || !props.chartId) && item.procedure_id === props.owner),
  ...props.project.vor_tolerances.filter(item => item.chart_id === (props.chartId || null))
    .map(item => ({ ...item, label: vorLabel(props.project, item), kind: 'vor', dataset: 'vor_tolerances', type: 'VOR 角容差' })),
])
</script>
<template>
  <details v-if="objects.length || (!owner && !chartId)" class="construction-list" open>
    <summary>{{ owner || chartId ? '构造结果' : '工程构造' }}<span class="count">{{ objects.length }}</span></summary>
    <button v-for="item in objects" :key="item.id" class="tree-row" :disabled="busy" :title="item.type + ' · ' + item.label"
      :aria-current="selection?.dataset === item.dataset && selection?.id === item.id ? 'true' : undefined"
      @click="$emit('open', item.kind, item.id)"><UiIcon name="curve" /><span>{{ item.label }}</span></button>
  </details>
</template>
