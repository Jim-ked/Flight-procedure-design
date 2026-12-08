<script setup>
import { computed, ref, watch } from 'vue'
import UiIcon from './UiIcon.vue'
const props = defineProps({ busy: Boolean, hasSelection: Boolean, projectOpen: Boolean, layersOpen: Boolean, rightOpen: Boolean, tableOpen: Boolean, editing: Boolean })
defineEmits(['command'])
const active = ref('视图')
watch(() => props.editing, value => { if (!value && active.value === '构造编辑') active.value = '分析' })
const sets = {
  '工程': [['save','save','保存工程'], ['project','folder','工程总览']],
  '数据': [['fixes','point','定位点'], ['obstacles','point','障碍物'], ['runways','table','跑道'], ['navaids','point','导航台'], ['table','table','属性表'], ['locate','locate','定位所选']],
  '程序': [['points','point','程序用点'], ['new','curve','新建构造'], ['tools','tools','工具箱'], ['locate','locate','定位所选']],
  '分析': [['tools','tools','工具箱'], ['new','curve','风螺旋']],
  '视图': [['projectPane','folder','工程目录'], ['layersPane','layers','图层'], ['right','pane','工具窗格'], ['table','table','属性表'], ['fit','fit','全部可见数据'], ['airport','locate','机场范围'], ['locate','locate','定位所选']],
  '构造编辑': [['new','curve','新建构造'], ['tools','tools','工具箱'], ['locate','locate','定位所选']],
}
const commands = computed(() => sets[active.value])
</script>
<template>
  <div class="workspace-ribbon">
    <nav class="ribbon-tabs" aria-label="主命令">
      <button v-for="name in Object.keys(sets).filter(name => name !== '构造编辑' || editing)" :key="name" :aria-pressed="active === name" @click="active = name">{{ name }}</button>
      <button disabled title="尚未接入">输出</button>
    </nav>
    <div class="ribbon-commands">
      <button v-for="[id, icon, name] in commands" :key="id" :disabled="(id === 'save' || id === 'new') && busy || id === 'locate' && !hasSelection"
        :aria-pressed="{ projectPane: projectOpen, layersPane: layersOpen, right: rightOpen, table: tableOpen }[id]"
        @click="$emit('command', id)"><UiIcon :name="icon" /><span>{{ name }}</span></button>
      <span class="ribbon-divider"></span>
      <button class="ribbon-small" @click="$emit('command', 'clear')"><UiIcon name="select" /><span>清除选择</span></button>
    </div>
  </div>
</template>
