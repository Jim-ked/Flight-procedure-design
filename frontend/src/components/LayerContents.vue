<script setup>
import { computed, ref, watch } from 'vue'
import { datasetNames } from '../display'
import UiIcon from './UiIcon.vue'
const props = defineProps({ layers: Array, settings: Object, selection: Object })
const emit = defineEmits(['changed', 'table', 'locate'])
const groups = computed(() => [...new Set(props.layers.map(layer => layer.group))])
const selectedId = ref(props.layers[0]?.id)
const selected = computed(() => props.layers.find(layer => layer.id === selectedId.value))
const hasTable = computed(() => selected.value && (selected.value.dataset in datasetNames || ['chart_points', 'leg_tracks'].includes(selected.value.dataset)))
watch(() => props.layers, layers => {
  if (!layers.some(layer => layer.id === selectedId.value)) selectedId.value = layers[0]?.id
}, { flush: 'sync' })
watch(() => props.selection, selection => {
  const layer = props.layers.find(layer => layer.dataset === selection?.dataset && layer.items.some(item => item.id === selection.id))
  if (layer) selectedId.value = layer.id
}, { immediate: true })
function change(layer, field, value) { props.settings.layers[layer.id][field] = value; emit('changed') }
const symbols = {
  fixes: 'M12 8a4 4 0 1 0 0 8a4 4 0 1 0 0-8', chart_points: 'M12 8a4 4 0 1 0 0 8a4 4 0 1 0 0-8',
  obstacles: 'M12 3 22 21H2Z', navaids: 'M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18',
  airport: 'M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18M12 7v10M7 12h10',
  runways: 'M3 8h18v8H3Z', nominal_turns: 'M2 19h8a9 9 0 0 0 9-9V2',
  leg_tracks: 'M3 20L21 4',
  vor_tolerances: 'M21 5L3 12L21 19M3 12H21',
  wind_spirals: 'M2 19C8 2 22 1 22 12S8 25 7 15S17 7 17 13',
}
</script>
<template>
  <section class="layer-contents" aria-label="图层目录">
    <div class="layer-toolbar">
      <button :disabled="!hasTable" @click="emit('table', selected.dataset, selected.procedureId, selected.chartId, selected.tableId)"><UiIcon name="table" />属性表</button>
      <button :disabled="!selected?.items.some(item => item.xy)" @click="emit('locate', selected.id)"><UiIcon name="locate" />图层定位</button>
    </div>
    <div class="layer-list">
      <details v-for="group in groups" :key="group" open>
        <summary><UiIcon name="folder" />{{ group }}</summary>
        <div v-for="layer in layers.filter(item => item.group === group)" :key="layer.id">
          <div class="layer-row" :class="{ selected: selectedId === layer.id }">
            <input type="checkbox" :aria-label="layer.name + '图层'" :checked="settings.layers[layer.id].visible"
              @change="change(layer, 'visible', $event.target.checked)" />
            <button class="layer-name" :aria-pressed="selectedId === layer.id" @click="selectedId = layer.id">
              <svg class="layer-symbol" viewBox="0 0 24 24" :style="{ color: settings.layers[layer.id].color }" aria-hidden="true"><path :d="symbols[layer.dataset]" /></svg>
              <span>{{ layer.name }}</span>
            </button>
            <span class="count">{{ layer.items.length }}</span>
          </div>
        </div>
      </details>
    </div>
    <div v-if="selected" class="layer-style">
      <label>颜色<input type="color" :aria-label="selected.name + '颜色'" :value="settings.layers[selected.id].color" @input="change(selected, 'color', $event.target.value)" /></label>
      <label><input type="checkbox" :aria-label="selected.name + '标注'" :checked="settings.layers[selected.id].labels" @change="change(selected, 'labels', $event.target.checked)" />标注</label>
    </div>
  </section>
</template>
