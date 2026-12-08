<script setup>
import { computed } from 'vue'
import UiIcon from './UiIcon.vue'
const props = defineProps({ project: Object, owner: String, selection: Object, busy: Boolean })
defineEmits(['open'])
const objects = computed(() => [
  ...props.project.nominal_turns.map(item => ({ ...item, kind: 'nominal', dataset: 'nominal_turns', type: '标称航迹' })),
  ...props.project.wind_spirals.map(item => ({ ...item, kind: 'spiral', dataset: 'wind_spirals', type: '风螺旋' })),
].filter(item => item.procedure_id === props.owner))
</script>
<template>
  <details class="construction-list" open>
    <summary>{{ owner ? '构造结果' : '工程构造' }}<span class="count">{{ objects.length }}</span></summary>
    <button v-for="item in objects" :key="item.id" class="tree-row" :disabled="busy" :title="item.type + ' · ' + item.inputs.name"
      :aria-current="selection?.dataset === item.dataset && selection?.id === item.id ? 'true' : undefined"
      @click="$emit('open', item.kind, item.id)"><UiIcon name="curve" /><span>{{ item.inputs.name }}</span></button>
  </details>
</template>
