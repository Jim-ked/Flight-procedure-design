<script setup>
import { computed, ref, watch } from 'vue'
import { datasetNames } from '../display'
import UiIcon from './UiIcon.vue'
const props = defineProps({ layers: Array, settings: Object, selection: Object, busy: Boolean })
const emit = defineEmits(['changed', 'table', 'object', 'locate'])
const groups = computed(() => [...new Set(props.layers.map(layer => layer.group))])
const selectedId = ref(props.layers[0].id)
const collapsed = ref([])
const selected = computed(() => props.layers.find(layer => layer.id === selectedId.value))
const hasTable = computed(() => selected.value.dataset in datasetNames || selected.value.dataset === 'procedure_points')
watch(() => props.layers, layers => {
  if (!layers.some(layer => layer.id === selectedId.value)) selectedId.value = layers[0].id
}, { flush: 'sync' })
watch(() => props.selection, selection => {
  const layer = props.layers.find(layer => layer.dataset === selection?.dataset && layer.items.some(item => item.id === selection.id))
  if (layer) selectedId.value = layer.id
}, { immediate: true })
function change(layer, field, value) { props.settings.layers[layer.id][field] = value; emit('changed') }
function toggle(id) { collapsed.value = collapsed.value.includes(id) ? collapsed.value.filter(value => value !== id) : [...collapsed.value, id] }
const symbols = {
  fixes: 'M12 8a4 4 0 1 0 0 8a4 4 0 1 0 0-8', procedure_points: 'M12 8a4 4 0 1 0 0 8a4 4 0 1 0 0-8',
  obstacles: 'M12 3 22 21H2Z', navaids: 'M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18',
  airport: 'M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18M12 7v10M7 12h10',
  runways: 'M3 8h18v8H3Z', nominal_turns: 'M2 19h8a9 9 0 0 0 9-9V2',
  wind_spirals: 'M2 19C8 2 22 1 22 12S8 25 7 15S17 7 17 13',
}
</script>
<template>
  <section class="layer-contents" aria-label="图层目录">
    <div class="layer-toolbar">
      <button :disabled="!hasTable" @click="emit('table', selected.dataset)"><UiIcon name="table" />属性表</button>
      <button :disabled="!selected.items.length" @click="emit('locate', selected.id)"><UiIcon name="locate" />图层定位</button>
    </div>
    <div class="layer-list">
      <details v-for="group in groups" :key="group" open>
        <summary><UiIcon name="folder" />{{ group }}</summary>
        <div v-for="layer in layers.filter(item => item.group === group)" :key="layer.id">
          <div class="layer-row" :class="{ selected: selectedId === layer.id }">
            <button v-if="layer.kind" class="layer-expand" :aria-label="'展开' + layer.name" :aria-expanded="!collapsed.includes(layer.id)" @click="toggle(layer.id)">{{ collapsed.includes(layer.id) ? '▸' : '▾' }}</button>
            <span v-else class="layer-expand"></span>
            <input type="checkbox" :aria-label="layer.name + '图层'" :checked="settings.layers[layer.id].visible"
              @change="change(layer, 'visible', $event.target.checked)" />
            <button class="layer-name" :aria-pressed="selectedId === layer.id" @click="selectedId = layer.id">
              <svg class="layer-symbol" viewBox="0 0 24 24" :style="{ color: settings.layers[layer.id].color }" aria-hidden="true"><path :d="symbols[layer.dataset]" /></svg>
              <span>{{ layer.name }}</span>
            </button>
          </div>
          <div v-if="layer.kind && !collapsed.includes(layer.id)" class="layer-objects">
            <button v-for="item in layer.items" :key="item.id" class="tree-row" :disabled="busy"
              :aria-current="selection?.dataset === layer.dataset && selection?.id === item.id ? 'true' : undefined"
              @click="selectedId = layer.id; emit('object', layer.kind, item.id)"><UiIcon name="curve" />{{ item.label }}</button>
          </div>
        </div>
      </details>
    </div>
    <div class="layer-style">
      <label>颜色<input type="color" :aria-label="selected.name + '颜色'" :value="settings.layers[selected.id].color" @input="change(selected, 'color', $event.target.value)" /></label>
      <label><input type="checkbox" :aria-label="selected.name + '标注'" :checked="settings.layers[selected.id].labels" @change="change(selected, 'labels', $event.target.checked)" />标注</label>
    </div>
  </section>
</template>
