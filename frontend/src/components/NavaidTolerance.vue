<script setup>
import { computed, ref } from 'vue'
import UiIcon from './UiIcon.vue'
import VorAngularTolerance from './VorAngularTolerance.vue'
import DmeDistanceTolerance from './DmeDistanceTolerance.vue'

defineProps({ method: String, project: Object, chartId: String, active: Boolean, busy: Boolean,
  object: Object, previewResult: Object, pending: Boolean, error: String })
defineEmits(['update:method', 'back', 'preview', 'locate', 'new', 'busy', 'applied', 'removed', 'draft-change'])
const editor = ref(null)
defineExpose({
  inputs: computed(() => editor.value?.inputs),
  picking: computed(() => editor.value?.picking),
  selectOnMap: selection => editor.value.selectOnMap(selection),
  cancelPick: () => editor.value?.cancelPick(),
})
</script>

<template>
  <section class="tolerance-tool" aria-label="导航设施定位容差工具">
    <div class="task-context">
      <button aria-label="返回工具目录" @click="$emit('back')"><UiIcon name="back" /></button>
      <select :value="method" aria-label="容差方法" :disabled="busy" @change="$emit('update:method', $event.target.value)">
        <option value="vor">VOR 单台角容差</option><option value="dme">DME 距离容差</option>
      </select>
    </div>
    <VorAngularTolerance v-if="method === 'vor'" ref="editor" :project="project" :chart-id="chartId" :active="active" :busy="busy"
      :object="object" :preview-result="previewResult" :pending="pending" :error="error"
      @preview="$emit('preview')" @locate="$emit('locate')" @new="$emit('new')" @busy="$emit('busy', $event)"
      @applied="$emit('applied', $event)" @removed="$emit('removed', $event)" @draft-change="$emit('draft-change', $event)" />
    <DmeDistanceTolerance v-else ref="editor" :project="project" :active="active" :busy="busy" />
  </section>
</template>

<style scoped>
.tolerance-tool { min-height: 0; display: flex; flex-direction: column; flex: 1; }
.task-context select { flex: 1; min-width: 0; }
</style>
