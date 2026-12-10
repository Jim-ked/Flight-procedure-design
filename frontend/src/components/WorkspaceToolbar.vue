<script setup>
import { ref, watch } from 'vue'
import UiIcon from './UiIcon.vue'
const props = defineProps({ hasSelection: Boolean, leftOpen: Boolean, rightOpen: Boolean, tableOpen: Boolean, tableActive: Boolean, selectedCount: Number, mapActive: Boolean })
defineEmits(['command', 'table-command'])
const tab = ref('view')
watch(() => props.tableActive, active => { tab.value = active ? 'table' : 'view' }, { immediate: true })
</script>
<template>
  <div class="workspace-ribbon">
    <nav class="ribbon-tabs" aria-label="功能区">
      <button :aria-pressed="tab === 'view'" @click="tab = 'view'">视图</button>
      <button :aria-pressed="tab === 'tools'" @click="tab = 'tools'">构造</button>
      <button v-if="tableActive" class="contextual-tab" :aria-pressed="tab === 'table'" @click="tab = 'table'">表</button>
    </nav>
    <nav class="ribbon-body" aria-label="工作区命令">
      <div class="ribbon-group">
        <div class="ribbon-commands">
          <button :aria-pressed="leftOpen" @click="$emit('command', 'contents')"><UiIcon name="layers" />内容</button>
          <button :aria-pressed="rightOpen" @click="$emit('command', 'right')"><UiIcon name="tools" />工具箱</button>
          <button :aria-pressed="tableOpen" @click="$emit('command', 'table')"><UiIcon name="table" />属性表</button>
        </div><span class="ribbon-caption">窗格</span>
      </div>
      <template v-if="tab === 'table'">
        <div class="ribbon-group"><div class="ribbon-commands ribbon-small">
          <button @click="$emit('table-command', 'select-all')">全选</button><button @click="$emit('table-command', 'invert')">反选</button>
          <button :disabled="!selectedCount" @click="$emit('table-command', 'clear')">清除选择</button>
        </div><span class="ribbon-caption">记录选择</span></div>
        <div class="ribbon-group"><div class="ribbon-commands">
          <button :disabled="!selectedCount" @click="$emit('table-command', 'locate')"><UiIcon name="locate" />定位所选</button>
          <button :disabled="selectedCount !== 1" @click="$emit('table-command', 'properties')"><UiIcon name="pane" />编辑属性</button>
        </div><span class="ribbon-caption">记录</span></div>
        <div class="ribbon-group"><div class="ribbon-commands">
          <button @click="$emit('table-command', 'find')"><UiIcon name="search" />查找</button><button @click="$emit('table-command', 'columns')"><UiIcon name="table" />列设置</button>
        </div><span class="ribbon-caption">表格</span></div>
      </template>
      <div v-else-if="tab === 'tools'" class="ribbon-group"><div class="ribbon-commands">
        <button @click="$emit('command', 'open-wind')"><UiIcon name="curve" />风螺旋</button>
      </div><span class="ribbon-caption">工程构造</span></div>
      <div v-else-if="mapActive" class="ribbon-group"><div class="ribbon-commands">
        <button @click="$emit('command', 'fit')"><UiIcon name="fit" />全部可见数据</button>
        <button @click="$emit('command', 'airport')"><UiIcon name="locate" />机场范围</button>
        <button :disabled="!hasSelection" @click="$emit('command', 'locate')"><UiIcon name="locate" />定位所选</button>
        <button :disabled="!hasSelection" @click="$emit('command', 'clear')"><UiIcon name="select" />清除选择</button>
      </div><span class="ribbon-caption">图面</span></div>
    </nav>
  </div>
</template>
