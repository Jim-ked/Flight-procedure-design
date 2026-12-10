<script setup>
import { ref } from 'vue'
import { datasetNames } from '../display'
import { request } from '../api'
import UiIcon from './UiIcon.vue'
import { tableRows } from '../tableRecords'
const props = defineProps({ tables: Array, busy: Boolean })
const emit = defineEmits(['open', 'import', 'changed', 'removed', 'busy'])
const menu = ref(null), renaming = ref(null), name = ref(''), error = ref('')
function showMenu(event, table) { event.preventDefault(); menu.value = table }
function rename(table) { renaming.value = table.id; name.value = table.name; menu.value = null }
async function saveName(table) {
  if (!name.value.trim()) return
  emit('busy', true); error.value = ''
  try { emit('changed', await request(`/project/tables/${table.id}`, 'PATCH', { name: name.value.trim() })); renaming.value = null }
  catch (failure) { error.value = failure.message }
  finally { emit('busy', false) }
}
async function remove(table) {
  menu.value = null
  if (!window.confirm(`删除“${table.name}”及其 ${table.records.length} 条项目记录？`)) return
  emit('busy', true); error.value = ''
  try { await request(`/project/tables/${table.id}`, 'DELETE'); emit('removed', table.id) }
  catch (failure) { error.value = failure.message }
  finally { emit('busy', false) }
}
</script>
<template>
  <section class="data-catalog" aria-label="项目数据库" @keydown.esc="menu = null; renaming = null">
    <div class="catalog-actions"><strong>项目数据库</strong><button :disabled="busy" @click="$emit('import', null)">导入…</button></div>
    <details v-for="(label, category) in datasetNames" :key="category" open>
      <summary>{{ label }}</summary>
      <div v-for="table in tables.filter(t => t.category === category)" :key="table.id" class="catalog-table">
        <form v-if="renaming === table.id" @submit.prevent="saveName(table)"><input v-model="name" aria-label="数据表名称" required /><button :disabled="busy">保存</button><button type="button" @click="renaming = null">取消</button></form>
        <div v-else class="table-row" @contextmenu="showMenu($event, table)">
          <button class="table-label" :title="table.name" @click="$emit('open', table.id)" @keydown.f2.prevent="rename(table)"><UiIcon name="table" /><span>{{ table.name }}</span><small>{{ table.category === 'runways' ? tableRows(table.records, true).length + ' 位置' : table.records.length }}</small></button>
          <button :aria-label="table.name + ' 操作'" @click="menu = menu?.id === table.id ? null : table">…</button>
        </div>
        <div v-if="menu?.id === table.id" role="menu" :aria-label="table.name + ' 菜单'">
          <button role="menuitem" @click="$emit('open', table.id); menu = null">属性表</button>
          <button role="menuitem" @click="$emit('open', table.id, true); menu = null">字段</button>
          <button role="menuitem" @click="$emit('import', table); menu = null">追加数据…</button>
          <button role="menuitem" @click="rename(table)">重命名</button>
          <button role="menuitem" :disabled="busy" @click="remove(table)">删除</button>
          <button role="menuitem" @click="menu = null">关闭菜单</button>
        </div>
      </div>
    </details>
    <p v-if="error" role="alert" class="error-message">{{ error }}</p>
  </section>
</template>
<style scoped>
.catalog-actions,.table-row,.table-label { display:flex; align-items:center; gap:5px; }
.catalog-actions { justify-content:space-between; margin:4px 0 8px; font-size:12px; }
.data-catalog details { margin:6px 0; }
.data-catalog summary { cursor:pointer; padding:3px; }
.catalog-table { padding-left:12px; }
.table-row button { background:transparent; border:0; padding:5px 3px; }
.table-label { flex:1; min-width:0; text-align:left; }
.table-label span { flex:1; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.table-label small { color:#647483; }
[role=menu] { display:flex; flex-direction:column; border:1px solid #bdc9d5; padding:3px; background:#fff; }
[role=menu] button { text-align:left; border:0; }
form { display:flex; flex-wrap:wrap; gap:3px; } form input { width:100%; min-width:0; }
</style>
