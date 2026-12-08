<script setup>
import UiIcon from './UiIcon.vue'
defineProps({ hasSelection: Boolean, leftOpen: Boolean, rightOpen: Boolean, tableOpen: Boolean })
defineEmits(['command'])
</script>
<template>
  <nav class="workspace-toolbar" aria-label="工作区命令">
    <div class="command-group">
      <button :aria-pressed="leftOpen" @click="$emit('command', 'contents')"><UiIcon name="layers" />内容</button>
      <button :aria-pressed="rightOpen" @click="$emit('command', 'right')"><UiIcon name="tools" />工具箱</button>
      <button :aria-pressed="tableOpen" @click="$emit('command', 'table')"><UiIcon name="table" />属性表</button>
    </div>
    <div class="command-group">
      <button @click="$emit('command', 'fit')"><UiIcon name="fit" />全部可见数据</button>
      <button @click="$emit('command', 'airport')"><UiIcon name="locate" />机场范围</button>
      <button :disabled="!hasSelection" @click="$emit('command', 'locate')"><UiIcon name="locate" />定位所选</button>
      <button :disabled="!hasSelection" @click="$emit('command', 'clear')"><UiIcon name="select" />清除选择</button>
    </div>
  </nav>
</template>
