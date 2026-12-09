<script setup>
import { ref, onActivated } from 'vue'
import { request } from '../api'
const props = defineProps({ procedureId: String, points: Array, busy: Boolean })
const emit = defineEmits(['updated', 'busy', 'locate'])
const rows = ref([]), pointId = ref(''), error = ref('')
const url = `/procedures/${props.procedureId}/point-sequence`
onActivated(async () => { try { rows.value = await request(url) } catch (e) { error.value = e.message } })
async function change(method, body, suffix = '') {
  error.value = ''; emit('busy', true)
  try { rows.value = await request(url + suffix, method, body); emit('updated', { procedureId: props.procedureId, items: rows.value.map(row => row.occurrence) }) }
  catch (e) { error.value = e.message }
  finally { emit('busy', false) }
}
function move(index, offset) {
  const ids = rows.value.map(r => r.occurrence.id)
  ;[ids[index], ids[index + offset]] = [ids[index + offset], ids[index]]
  change('PUT', { occurrence_ids: ids })
}
</script>
<template>
  <section class="workspace-view" aria-label="程序点序表">
    <form class="attribute-tools" @submit.prevent="change('POST', { point_ids: [pointId] })">
      <select v-model="pointId" aria-label="本图用点" required :disabled="busy"><option disabled value="">选择本图用点</option><option v-for="row in points" :key="row.point.id" :value="row.point.id">{{ row.label }}</option></select>
      <button :disabled="busy || !pointId">追加经过</button><span>{{ rows.length }} 次经过</span>
    </form>
    <p v-if="error" class="error-message" role="alert">{{ error }}</p>
    <div class="sequence-body"><table><thead><tr><th>顺序</th><th>点名</th><th>操作</th></tr></thead><tbody>
      <tr v-for="(row, index) in rows" :key="row.occurrence.id"><td>{{ index + 1 }}</td><td>{{ row.location.label }}</td><td>
        <button :disabled="busy || index === 0" :aria-label="`上移第 ${index + 1} 项`" @click="move(index, -1)">↑</button>
        <button :disabled="busy || index === rows.length - 1" :aria-label="`下移第 ${index + 1} 项`" @click="move(index, 1)">↓</button>
        <button @click="$emit('locate', row.occurrence.chart_point_id)">定位</button>
        <button :disabled="busy" :aria-label="`移除第 ${index + 1} 次经过`" @click="change('DELETE', undefined, '/' + row.occurrence.id)">移除</button>
      </td></tr>
    </tbody></table></div>
  </section>
</template>
<style scoped>
.attribute-tools select { width: 220px; min-width: 0; }
.attribute-tools span { white-space: nowrap; }
.sequence-body { overflow: auto; flex: 1; }
table { width: 100%; border-collapse: collapse; font-size: 13px; }
th, td { padding: 3px 8px; border-bottom: 1px solid #dce1e8; text-align: left; }
th { position: sticky; top: 0; background: #eef1f5; }
td button { padding: 2px 6px; margin-right: 4px; }
</style>
