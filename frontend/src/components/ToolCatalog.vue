<script setup>
import { computed, ref } from 'vue'
import UiIcon from './UiIcon.vue'
defineEmits(['open'])
const props = defineProps({ groups: Array })
const query = ref('')
const editors = new Set(['wind_spiral', 'key_positions', 'coordinates', 'navaid_tolerance'])
const available = tool => editors.has(tool.id) && tool.actions.length > 0
const filtered = computed(() => props.groups.map(group => ({ ...group,
  tools: group.tools.filter(tool => tool.label.toLowerCase().includes(query.value.toLowerCase())),
})).filter(group => group.tools.length))
</script>
<template>
  <section class="tool-catalog" aria-label="工具目录">
    <div class="pane-search"><UiIcon name="search" /><input v-model="query" type="search" aria-label="查找工具" placeholder="查找工具" /></div>
    <div class="catalog-tree">
      <details v-for="(group, index) in filtered" :key="group.id" :open="index === 0 || !!query">
        <summary><UiIcon name="tools" />{{ group.label }}</summary>
        <button v-for="tool in group.tools" :key="tool.id" class="tree-row tool-row" :disabled="!available(tool)"
          :title="available(tool) ? '打开' + tool.label : tool.actions.length ? '后端已接入，操作面板待接入' : '尚未接入'"
          @click="$emit('open', tool.id)"><UiIcon name="hammer" />{{ tool.label }}</button>
      </details>
    </div>
  </section>
</template>
