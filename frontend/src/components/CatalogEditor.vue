<script setup>
import { computed, nextTick, ref } from 'vue'
import { request } from '../api'

const props = defineProps({ project: Object, busy: Boolean })
const emit = defineEmits(['updated', 'busy'])
const menu = ref(null), menuElement = ref(null), form = ref(null), dialog = ref(null)
const name = ref(''), number = ref(''), kind = ref('departure'), chartId = ref(''), error = ref('')
let returnFocus
const labels = { project: '项目', chart: '航图', procedure: '程序' }
const title = computed(() => form.value ? ({ addChart: '添加航图', addProcedure: '添加程序', move: '归入航图',
  rename: '重命名' + labels[form.value.target.kind], remove: '删除' + labels[form.value.target.kind] }[form.value.action]) : '')
const actions = computed(() => {
  if (!menu.value) return []
  const type = menu.value.target.kind
  return [
    ...(type === 'project' ? [{ id: 'addChart', name: '添加航图…' }] : []),
    ...(type === 'chart' ? [{ id: 'addProcedure', name: '添加程序…' }] : []),
    { id: 'rename', name: '重命名…' },
    ...(type === 'procedure' ? [{ id: 'move', name: '归入航图…', disabled: !props.project.charts.length }] : []),
    ...(type !== 'project' ? [{ id: 'remove', name: '删除…' }] : []),
  ]
})
const deletion = computed(() => {
  if (form.value?.action !== 'remove') return ''
  const target = form.value.target
  const owners = target.kind === 'chart' ? props.project.procedures.filter(p => p.chart_id === target.id) : [target]
  const count = [...props.project.nominal_turns, ...props.project.wind_spirals].filter(o => owners.some(p => p.id === o.procedure_id)).length
  return target.kind === 'chart' ? `删除“${target.name}”及其 ${owners.length} 个程序、${count} 个构造？` : `删除“${target.name}”及其用点、点序和 ${count} 个构造？`
})
async function openMenu(event, target) {
  event.preventDefault(); event.stopPropagation()
  if (props.busy) return
  returnFocus = event.currentTarget
  const bounds = returnFocus.getBoundingClientRect()
  menu.value = { target, x: Math.max(4, Math.min(event.clientX || bounds.left, innerWidth - 200)),
    y: Math.max(4, Math.min(event.clientY || bounds.bottom, innerHeight - 170)) }
  await nextTick()
  menuElement.value.querySelector('button').focus()
}
function closeMenu() { menu.value = null; returnFocus?.focus() }
function menuKeys(event) {
  if (event.key === 'Escape') { event.preventDefault(); closeMenu() }
  if (!['ArrowDown', 'ArrowUp'].includes(event.key)) return
  event.preventDefault()
  const buttons = [...menuElement.value.querySelectorAll('button:not(:disabled)')]
  const index = buttons.indexOf(document.activeElement)
  buttons[(index + (event.key === 'ArrowDown' ? 1 : -1) + buttons.length) % buttons.length].focus()
}
async function edit(action, target) {
  if (props.busy) return
  menu.value = null
  form.value = { action, target }
  name.value = action === 'rename' ? target.name : ''
  number.value = action === 'rename' ? target.number ?? '' : ''
  kind.value = 'departure'
  chartId.value = target.chart_id ?? ''
  error.value = ''
  await nextTick()
  dialog.value.showModal()
  dialog.value.querySelector('input, select, button').focus()
}
function closeForm() { if (!props.busy) { form.value = null; returnFocus?.focus() } }
async function submit() {
  const { action, target } = form.value
  const url = target.kind === 'project' ? '/project' : `/${target.kind === 'chart' ? 'charts' : 'procedures'}/${encodeURIComponent(target.id)}`
  emit('busy', true); error.value = ''
  try {
    let result
    if (action === 'addChart') result = await request('/charts', 'POST', { name: name.value, number: number.value })
    else if (action === 'addProcedure') result = await request(url + '/procedures', 'POST', { name: name.value, kind: kind.value })
    else if (action === 'move') result = await request(url + '/chart', 'PUT', { chart_id: chartId.value })
    else if (action === 'rename') result = await request(url, 'PATCH', { name: name.value, ...(target.kind === 'chart' ? { number: number.value } : {}) })
    else await request(url, 'DELETE')
    form.value = null
    emit('updated', { action, target, result })
  } catch (failure) { error.value = failure.message }
  finally { emit('busy', false) }
}
defineExpose({ openMenu, edit })
</script>

<template>
  <Teleport to="body">
    <div v-if="menu" class="catalog-menu-cover" @pointerdown.self="closeMenu" @contextmenu.prevent.self="closeMenu">
      <div ref="menuElement" class="catalog-menu" role="menu" :aria-label="labels[menu.target.kind] + '操作'"
        :style="{ left: menu.x + 'px', top: menu.y + 'px' }" @keydown="menuKeys">
        <button v-for="item in actions" :key="item.id" role="menuitem" :disabled="item.disabled"
          @click="edit(item.id, menu.target)">{{ item.name }}<span v-if="item.id === 'rename'">F2</span></button>
      </div>
    </div>
    <dialog v-if="form" ref="dialog" class="catalog-dialog" :aria-label="title" @cancel.prevent="closeForm">
      <form @submit.prevent="submit">
        <header class="dialog-header"><h2>{{ title }}</h2></header>
        <div class="dialog-body">
          <p v-if="form.action === 'remove'">{{ deletion }}</p>
          <label v-else-if="form.action === 'move'">航图<select v-model="chartId" required :disabled="busy">
            <option value="" disabled>选择航图</option><option v-for="chart in project.charts" :key="chart.id" :value="chart.id">{{ chart.name }}</option>
          </select></label>
          <template v-else>
            <label>名称<input v-model="name" autofocus required :disabled="busy" /></label>
            <label v-if="form.action === 'addChart' || (form.action === 'rename' && form.target.kind === 'chart')">图号<input v-model="number" :disabled="busy" /></label>
            <label v-if="form.action === 'addProcedure'">程序类型<select v-model="kind" :disabled="busy"><option value="departure">离场</option><option value="arrival">进场</option><option value="approach">进近</option></select></label>
          </template>
          <p v-if="error" class="error-message" role="alert">{{ error }}</p>
        </div>
        <footer class="dialog-footer"><button type="button" :disabled="busy" @click="closeForm">取消</button>
          <button :class="form.action === 'remove' ? 'danger-text' : 'primary'" :disabled="busy || (!['remove', 'move'].includes(form.action) && !name.trim())" type="submit">{{ form.action === 'remove' ? '删除' : '确定' }}</button></footer>
      </form>
    </dialog>
  </Teleport>
</template>

<style scoped>
.catalog-menu-cover { position: fixed; inset: 0; z-index: 100; }
.catalog-menu { position: fixed; width: 194px; padding: 4px; background: white; border: 1px solid #aebaca; box-shadow: 2px 3px 8px #0003; }
.catalog-menu button { display: flex; justify-content: space-between; width: 100%; padding: 7px 12px; text-align: left; border: 0; background: white; font-size: 12px; }
.catalog-menu button:hover,.catalog-menu button:focus-visible { background: #e2effd; }
.catalog-menu button span { color: #647483; }
.catalog-dialog { width: min(390px, calc(100vw - 32px)); }
.catalog-dialog .dialog-body { display: grid; gap: 12px; }
.catalog-dialog label { display: grid; gap: 5px; }
.catalog-dialog p { margin: 0; overflow-wrap: anywhere; }
</style>
