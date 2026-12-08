<script setup>
import { computed } from 'vue'
import UiIcon from './UiIcon.vue'
const props = defineProps({ layers: Array, settings: Object, title: String })
const emit = defineEmits(['changed', 'table'])
const groups = computed(() => [...new Set(props.layers.map(layer => layer.group))])
function change(layer, field, value) { props.settings.layers[layer.id][field] = value; emit('changed') }
</script>
<template>
  <section class="layer-contents" aria-label="图层目录">
    <div class="tree-title"><UiIcon name="layers" />{{ title }}</div>
    <details v-for="group in groups" :key="group" open>
      <summary><UiIcon name="folder" />{{ group }}</summary>
      <div v-for="layer in layers.filter(item => item.group === group)" :key="layer.id" class="layer-row">
        <input type="checkbox" :aria-label="layer.name + '图层'" :checked="settings.layers[layer.id].visible"
          @change="change(layer, 'visible', $event.target.checked)" />
        <input type="color" class="layer-color" :aria-label="layer.name + '颜色'" :value="settings.layers[layer.id].color"
          @input="change(layer, 'color', $event.target.value)" />
        <button class="layer-name" @dblclick="emit('table', layer.dataset)" :title="layer.name">{{ layer.name }}</button>
        <button class="label-toggle" :aria-label="layer.name + '标注'" :aria-pressed="settings.layers[layer.id].labels"
          @click="change(layer, 'labels', !settings.layers[layer.id].labels)">A</button>
      </div>
    </details>
  </section>
</template>
