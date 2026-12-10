<script setup>
import { nextTick, onMounted, onUnmounted, reactive, ref } from 'vue'
import { request } from '../api'
import { permitWrite, pickProjectFile, projectFileHandle, writeProjectFile } from '../projectFiles'

const props = defineProps({ project: Object, dirty: Boolean, unapplied: Boolean, busy: Boolean, saveViews: Function })
const emit = defineEmits(['busy', 'activated', 'saved', 'error'])
const menu = ref(null), dialog = ref(null), mode = ref(null), pending = ref(null)
const fileName = ref(''), failure = ref('')
let fileHandle = null, backendPath = null
const draft = reactive({ name: '', airport_name: '', icao: '', latitude_deg: '', longitude_deg: '', geographic_datum: '' })

async function initialize(project, path) {
  backendPath = path
  fileHandle = project && !path ? await projectFileHandle(project.id) ?? null : null
  fileName.value = fileHandle?.name ?? path?.split(/[\\/]/).at(-1) ?? ''
  return Boolean(path || fileHandle)
}
function closeMenu() { if (menu.value) menu.value.open = false }
function outsideMenu(event) { if (menu.value && !menu.value.contains(event.target)) closeMenu() }
onMounted(() => document.addEventListener('pointerdown', outsideMenu))
onUnmounted(() => document.removeEventListener('pointerdown', outsideMenu))
async function showDialog(value) {
  closeMenu(); failure.value = ''; mode.value = value
  await nextTick()
  if (!dialog.value.open) dialog.value.showModal()
  dialog.value.querySelector('input, button').focus()
}
function cancel() {
  if (props.busy) return
  const backToNew = mode.value === 'confirm' && pending.value?.kind === 'new'
  pending.value = null
  if (backToNew) showDialog('new')
  else mode.value = null
}
function newProject() {
  if (props.busy) return
  Object.assign(draft, { name: '', airport_name: '', icao: '', latitude_deg: '', longitude_deg: '', geographic_datum: '' })
  showDialog('new')
}
async function openProject() {
  if (props.busy) return
  closeMenu()
  try {
    const handle = await pickProjectFile()
    if (!handle) return
    const data = JSON.parse(await (await handle.getFile()).text())
    await prepareSwitch({ kind: 'open', handle, data })
  } catch (error) { emit('error', error.message) }
}
async function prepareSwitch(action) {
  pending.value = action
  if (props.dirty || props.unapplied) await showDialog('confirm')
  else await switchProject()
}
async function switchProject() {
  emit('busy', true); failure.value = ''
  const action = pending.value
  try {
    const state = await request(action.kind === 'new' ? '/project/new' : '/project/load', 'POST', action.data)
    fileHandle = action.kind === 'open' ? action.handle : null
    backendPath = null
    fileName.value = fileHandle?.name ?? ''
    mode.value = null; pending.value = null
    emit('activated', { ...state, unsaved: action.kind === 'new' })
    if (fileHandle) await projectFileHandle(state.project.id, fileHandle)
  } catch (error) {
    if (mode.value) failure.value = error.message
    else emit('error', error.message)
  } finally { emit('busy', false) }
}
async function save(asNewFile = false) {
  if (props.busy || !props.project) return false
  closeMenu()
  try {
    let target = fileHandle
    if (asNewFile || (!target && !backendPath)) {
      target = await pickProjectFile(true)
      if (!target) return false
    }
    if (target) await permitWrite(target)
    emit('busy', true)
    await props.saveViews()
    if (target) {
      const response = await fetch('/api/project/file')
      if (!response.ok) throw new Error(`读取项目失败：${response.status}`)
      await writeProjectFile(target, await response.text())
      fileHandle = target; backendPath = null; fileName.value = target.name
      await request('/project/browser-file', 'POST')
      await projectFileHandle(props.project.id, target)
    } else await request('/project/save', 'POST', {})
    emit('saved')
    return true
  } catch (error) {
    if (mode.value === 'confirm') failure.value = error.message
    else emit('error', error.message)
    return false
  }
  finally { emit('busy', false) }
}
async function saveThenSwitch() {
  if (await save()) await switchProject()
}
defineExpose({ initialize, save, newProject, openProject })
</script>

<template>
  <details ref="menu" class="project-file-menu" @keydown.esc="closeMenu">
    <summary :aria-disabled="busy">文件</summary>
    <div role="menu" aria-label="项目文件">
      <button role="menuitem" :disabled="busy" @click="newProject">新建项目…</button>
      <button role="menuitem" :disabled="busy" @click="openProject">打开项目…</button>
      <button role="menuitem" :disabled="busy || !project" @click="save()">保存<span>Ctrl+S</span></button>
      <button role="menuitem" :disabled="busy || !project" @click="save(true)">另存为…</button>
      <div v-if="project" class="file-name" :title="fileName">{{ fileName || '尚未保存到文件' }}</div>
    </div>
  </details>
  <Teleport to="body">
    <dialog v-if="mode" ref="dialog" class="project-file-dialog" :aria-label="mode === 'new' ? '新建项目' : '切换项目'" @cancel.prevent="cancel">
      <form v-if="mode === 'new'" @submit.prevent="prepareSwitch({ kind: 'new', data: { ...draft } })">
        <header class="dialog-header"><h2>新建项目</h2></header>
        <div class="dialog-body">
          <label>项目名称<input v-model="draft.name" required autofocus :disabled="busy" /></label>
          <label>机场名称<input v-model="draft.airport_name" required :disabled="busy" /></label>
          <label>ICAO<input v-model="draft.icao" required :disabled="busy" /></label>
          <label>项目地理基准<select v-model="draft.geographic_datum" required :disabled="busy"><option disabled value="">请选择</option><option>WGS84</option><option>CGCS2000</option><option>Beijing1954</option></select></label>
          <div class="arp-fields">
            <label>ARP 纬度 (°)<input v-model="draft.latitude_deg" type="number" min="-90" max="90" step="any" required :disabled="busy" /></label>
            <label>ARP 经度 (°)<input v-model="draft.longitude_deg" type="number" min="-180" max="180" step="any" required :disabled="busy" /></label>
          </div>
          <p v-if="failure" class="error-message" role="alert">{{ failure }}</p>
        </div>
        <footer class="dialog-footer"><button type="button" :disabled="busy" @click="cancel">取消</button><button class="primary" :disabled="busy">创建</button></footer>
      </form>
      <template v-else>
        <header class="dialog-header"><h2>切换项目</h2></header>
        <div class="dialog-body"><p>{{ unapplied ? '当前项目有未应用参数。切换将丢弃这些参数及未保存修改。' : '当前项目有未保存修改。' }}</p>
          <p v-if="failure" class="error-message" role="alert">{{ failure }}</p></div>
        <footer class="dialog-footer"><button :disabled="busy" @click="cancel">取消</button>
          <button :disabled="busy" @click="switchProject">不保存，继续</button>
          <button class="primary" :disabled="busy || unapplied" :title="unapplied ? '请先返回并应用参数' : ''" @click="saveThenSwitch">保存并继续</button></footer>
      </template>
    </dialog>
  </Teleport>
</template>

<style scoped>
.project-file-menu { position: relative; font-size: 12px; }
.project-file-menu summary { list-style: none; padding: 5px 9px; cursor: pointer; }
.project-file-menu[open] summary { background: #e2effd; }
.project-file-menu [role=menu] { position: absolute; z-index: 90; top: 28px; left: 0; width: 220px; padding: 4px; background: white; border: 1px solid #aebaca; box-shadow: 2px 3px 8px #0003; }
.project-file-menu button { display: flex; justify-content: space-between; width: 100%; padding: 7px 10px; text-align: left; }
.project-file-menu button span { color: #647483; }
.file-name { border-top: 1px solid #cbd1d9; margin-top: 4px; padding: 7px 10px; color: #647483; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.project-file-dialog { width: min(440px, calc(100vw - 32px)); }
.project-file-dialog .dialog-body { display: grid; gap: 12px; }
.project-file-dialog label { display: grid; gap: 4px; }
.arp-fields { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
</style>
