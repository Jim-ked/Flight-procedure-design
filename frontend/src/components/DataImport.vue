<script setup>
import { computed, ref, watch } from 'vue'
import { request } from '../api'
import { datasetNames } from '../display'
import TableFields from './TableFields.vue'
const props = defineProps({ project: Object, target: Object, busy: Boolean })
const emit = defineEmits(['imported', 'busy', 'draft-change', 'cancel'])
const category = ref('fixes'), name = ref(''), datum = ref(''), content = ref(''), inspection = ref(null), fields = ref([]), error = ref(''), checked = ref(null), mode = ref('fields')
const targetId = ref(''), filename = ref('')
const targets = computed(() => props.project.tables.filter(t => t.category === category.value))
const target = computed(() => props.project.tables.find(t => t.id === targetId.value))
const protectedNames = computed(() => inspection.value?.fields.filter(Boolean).map(f => f.name) || [])
const ready = computed(() => inspection.value && !inspection.value.missing.length && fields.value.every(f => f.type) && datum.value && (target.value || name.value.trim()))
watch(() => props.target, value => {
  category.value = value?.category || 'fixes'; targetId.value = value?.id || ''; name.value = ''; datum.value = ''
  content.value = ''; filename.value = ''; inspection.value = null; checked.value = null; error.value = ''
}, { immediate: true })
watch([category, content], async () => {
  checked.value = null; inspection.value = null; fields.value = []
  if (!content.value) return
  const text = content.value, kind = category.value
  try {
    const data = await request('/project/tables/inspect', 'POST', { category: kind, content: text })
    if (kind !== category.value || text !== content.value) return
    inspection.value = data
    fields.value = target.value ? target.value.fields.map(f => ({ ...f })) : data.headers.map((name, i) => data.fields[i] || { name, alias: name, type: '', nullable: true, max_length: null, unit: '', decimals: null })
  } catch (failure) { error.value = failure.message }
})
watch([content, fields, name, datum, targetId], () => { checked.value = null; emit('draft-change', !!content.value) }, { deep: true })
watch(targetId, () => { if (target.value) fields.value = target.value.fields.map(f => ({ ...f })) })
async function loadFile(event) {
  const file = event.target.files[0]
  if (!file) return
  error.value = ''
  try { content.value = new TextDecoder('utf-8', { fatal: true }).decode(await file.arrayBuffer()); filename.value = file.name; if (!name.value) name.value = file.name.replace(/\.csv$/i, '') }
  catch (failure) { content.value = ''; inspection.value = null; error.value = '文件必须使用 UTF-8 编码：' + failure.message }
}
function payload() { return { category: category.value, name: target.value?.name || name.value.trim(), datum: datum.value, content: content.value, fields: fields.value, target_id: targetId.value || null } }
async function run(commit) {
  emit('busy', true); error.value = ''
  try {
    const result = await request('/project/tables/' + (commit ? 'import' : 'preview'), 'POST', payload())
    if (commit) { content.value = ''; emit('draft-change', false); emit('imported', result) }
    else { checked.value = result; mode.value = 'preview' }
  } catch (failure) { error.value = failure.message }
  finally { emit('busy', false) }
}
</script>
<template>
  <section class="workspace-view import-view" aria-label="导入项目数据">
    <div class="import-settings">
      <label>类别<select v-model="category" :disabled="busy" @change="targetId = ''"><option v-for="(label, key) in datasetNames" :key="key" :value="key">{{ label }}</option></select></label>
      <label>导入方式<select v-model="targetId" :disabled="busy"><option value="">新建数据表</option><option v-for="table in targets" :key="table.id" :value="table.id">追加到 {{ table.name }}</option></select></label>
      <label v-if="!targetId">表名<input v-model="name" :disabled="busy" /></label>
      <label>输入地理基准<select v-model="datum" :disabled="busy"><option value="" disabled>请选择</option><option>WGS84</option><option>CGCS2000</option><option>Beijing1954</option></select></label>
    </div>
    <div class="attribute-tools"><label class="file-button">选择 CSV<input type="file" accept=".csv,text/csv" :disabled="busy" @change="loadFile" /></label><span>{{ filename }}</span><a :href="`/api/project/tables/template/${category}`" :download="`${category}.csv`">下载模板</a><span>项目基准：{{ project.geographic_datum }}</span></div>
    <p v-if="error" role="alert" class="error-message">{{ error }}</p>
    <p v-if="inspection?.missing.length" role="alert" class="error-message">缺少字段：{{ inspection.missing.join('、') }}</p>
    <template v-if="inspection">
      <div class="attribute-tools"><button :aria-pressed="mode === 'fields'" @click="mode = 'fields'">字段</button><button :aria-pressed="mode === 'preview'" @click="mode = 'preview'">记录预览</button><span>{{ inspection.count }} 条</span><span v-if="checked" role="status">校验通过 · 导入后 {{ checked.total }} 条</span></div>
      <TableFields v-if="mode === 'fields'" :fields="fields" :protected-names="target ? fields.map(f => f.name) : protectedNames" :busy="busy || !!target" import-mode @change="fields = $event.fields" />
      <div v-else class="import-preview"><table><thead><tr><th v-for="header in inspection.headers" :key="header">{{ header }}</th></tr></thead><tbody><tr v-for="(row, index) in inspection.rows" :key="index"><td v-for="header in inspection.headers" :key="header">{{ row[header] }}</td></tr></tbody></table></div>
    </template>
    <div v-else class="import-empty">UTF-8 CSV · 十进制度 · 米</div>
    <footer class="import-actions"><button :disabled="busy" @click="$emit('cancel')">取消</button><button :disabled="busy || !ready" @click="run(false)">校验预览</button><button class="primary" :disabled="busy || !checked" @click="run(true)">导入</button></footer>
  </section>
</template>
<style scoped>
.import-view { min-width:0; } .import-settings { display:flex; flex-wrap:wrap; gap:7px; padding:7px; border-bottom:1px solid #cbd5df; }
.import-settings label { display:grid; gap:3px; min-width:130px; flex:1; } .import-settings input,.import-settings select { min-width:0; width:100%; box-sizing:border-box; }
.attribute-tools { flex-wrap:wrap; } .file-button { position:relative; border:1px solid #bac9d6; padding:4px 7px; overflow:hidden; cursor:pointer; }
.file-button input { position:absolute; inset:0; opacity:0; width:100%; cursor:pointer; }
.import-preview { flex:1; min-height:0; overflow:auto; } table { border-collapse:collapse; font-size:12px; } th,td { white-space:nowrap; padding:4px 8px; border:1px solid #d5dce4; } th { position:sticky; top:0; background:#edf2f6; font-weight:normal; }
.import-actions { display:flex; justify-content:flex-end; gap:6px; border-top:1px solid #cbd5df; padding:6px; flex-shrink:0; margin-top:auto; }
.import-empty { padding:20px; color:#65778a; } .error-message { margin:0; padding:4px 8px; max-height:64px; overflow:auto; flex-shrink:0; }
</style>
