<script setup>
import { onMounted, ref } from 'vue'
const props = defineProps({ params: Object })
const value = ref(props.params.value ?? ''), input = ref(null)
onMounted(() => input.value.focus())
defineExpose({ getValue: () => value.value })
</script>
<template>
  <select ref="input" v-model="value" :aria-label="params.colDef.headerName" @change="params.stopEditing()">
    <option v-for="(label, key) in params.choices" :key="key" :value="key">{{ label }}</option>
  </select>
</template>
<style scoped>
select { width:100%; height:100%; min-width:0; border:0; border-radius:0; font:inherit; padding:0 4px; }
</style>
