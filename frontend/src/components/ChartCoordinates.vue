<script setup>
import { computed, onMounted, ref } from 'vue'
import { request } from '../api'
const props = defineProps({ project: Object, chartId: String, busy: Boolean })
const emit = defineEmits(['busy', 'applied', 'back'])
const chart = computed(() => props.project.charts.find(c => c.id === props.chartId))
const epsg = ref(chart.value?.coordinates?.epsg || ''), options = ref([]), query = ref(''), error = ref('')
const filtered = computed(() => options.value.filter(o => `${o.epsg} ${o.name}`.toLowerCase().includes(query.value.toLowerCase())))
onMounted(async () => { try { options.value = await request('/coordinate-systems') } catch (failure) { error.value = failure.message } })
async function apply() {
  emit('busy', true); error.value = ''
  try { emit('applied', props.chartId, await request(`/charts/${props.chartId}/coordinates`, 'PUT', { epsg: Number(epsg.value) })) }
  catch (failure) { error.value = failure.message }
  finally { emit('busy', false) }
}
</script>
<template>
  <section class="chart-coordinates" aria-label="航图坐标设置">
    <div class="task-context"><button @click="$emit('back')">返回工具箱</button></div>
    <form v-if="chart" @submit.prevent="apply">
      <div class="coordinate-body">
        <strong>{{ chart.name }}</strong>
        <p>地理基准：{{ project.geographic_datum }}</p>
        <label>查找投影<input v-model="query" type="search" placeholder="名称或 EPSG" /></label>
        <label>投影坐标系<select v-model="epsg" aria-label="投影坐标系" required size="9"><option v-for="option in filtered" :key="option.epsg" :value="option.epsg">EPSG:{{ option.epsg }} · {{ option.name }}</option></select></label>
        <p>X / E（东）、Y / N（北）· 米</p>
        <p>本图全部引用 · {{ chart.data_references.length }} 张表</p>
        <p v-if="chart.coordinates">当前：EPSG:{{ chart.coordinates.epsg }}</p>
        <p v-if="error" role="alert" class="error-message">{{ error }}</p>
      </div>
      <footer class="nominal-actions"><button class="primary" :disabled="busy || !epsg">应用到本图</button></footer>
    </form>
    <p v-else>请先打开航图。</p>
  </section>
</template>
<style scoped>
.chart-coordinates, form { min-height:0; display:flex; flex-direction:column; flex:1; }
.coordinate-body { padding:10px; overflow:auto; flex:1; font-size:12px; }
label { display:grid; gap:4px; margin:10px 0; } input, select { width:100%; min-width:0; box-sizing:border-box; } select { font-size:12px; }
</style>
