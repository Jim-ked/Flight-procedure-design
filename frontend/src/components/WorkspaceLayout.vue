<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { Splitpanes, Pane } from 'splitpanes'

const props = defineProps({ leftOpen: Boolean, rightOpen: Boolean })
const width = ref(window.innerWidth)
const leftWidth = ref(220), rightWidth = ref(320)
const percent = pixels => pixels / width.value * 100
const leftSize = computed(() => props.leftOpen ? percent(leftWidth.value) : 0)
const rightSize = computed(() => props.rightOpen ? percent(rightWidth.value) : 0)
function resized({ event, panes }) {
  if (!event) return
  if (props.leftOpen) leftWidth.value = panes[0].size * width.value / 100
  if (props.rightOpen) rightWidth.value = panes[2].size * width.value / 100
}
function resizeWindow() { width.value = window.innerWidth }
onMounted(() => window.addEventListener('resize', resizeWindow))
onUnmounted(() => window.removeEventListener('resize', resizeWindow))
</script>
<template>
  <Splitpanes class="desktop-panes" :class="{ 'left-closed': !leftOpen, 'right-closed': !rightOpen }" :maximize-panes="false" @resized="resized">
    <Pane v-show="leftOpen" :size="leftSize" :min-size="leftOpen ? percent(180) : 0" :max-size="leftOpen ? percent(300) : 0"><slot name="contents" /></Pane>
    <Pane :size="100 - leftSize - rightSize" :min-size="percent(360)"><slot /></Pane>
    <Pane v-show="rightOpen" :size="rightSize" :min-size="rightOpen ? percent(300) : 0" :max-size="rightOpen ? percent(460) : 0"><slot name="tools" /></Pane>
  </Splitpanes>
</template>
