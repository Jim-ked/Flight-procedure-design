<script setup>
import { computed, reactive, ref, watch } from 'vue'
import PointUseFields from './PointUseFields.vue'
import { pointUseDraft, pointUseInput } from '../pointUse'
import { positionLabel, pathName } from '../display'
import { request } from '../api'

const props = defineProps({ project: Object, procedure: Object, selected: Array, busy: Boolean })
const emit = defineEmits(['updated', 'busy', 'draft-change'])
const drafts = reactive({}), error = ref('')
const use = computed(() => props.selected.length === 1 ? props.procedure.point_uses.find(item => item.id === props.selected[0]) : null)
const key = computed(() => use.value ? `${props.procedure.id}/${use.value.id}` : null)
const draft = computed(() => drafts[key.value])
const changed = computed(() => use.value && draft.value && JSON.stringify(draft.value) !== JSON.stringify(pointUseDraft(use.value)))
const paths = computed(() => use.value ? props.procedure.paths.filter(path => path.occurrences.some(item => item.anchor.point_use_id === use.value.id)) : [])
watch(use, value => { error.value = ''; if (value) drafts[key.value] ??= pointUseDraft(value) }, { immediate: true })
watch(drafts, () => emit('draft-change', props.project.procedures.some(owner => owner.point_uses.some(item => {
  const cached = drafts[`${owner.id}/${item.id}`]
  return cached && JSON.stringify(cached) !== JSON.stringify(pointUseDraft(item))
}))), { deep: true })
function reset() { drafts[key.value] = pointUseDraft(use.value); error.value = '' }
async function apply() {
  error.value = ''; emit('busy', true)
  const owner = props.procedure.id, id = use.value.id
  try {
    const state = await request(`/procedures/${encodeURIComponent(owner)}/point-uses/${encodeURIComponent(id)}`, 'PUT', pointUseInput(draft.value))
    emit('updated', owner, state)
    drafts[`${owner}/${id}`] = pointUseDraft(state.point_use)
  } catch (failure) { error.value = failure.message }
  finally { emit('busy', false) }
}
</script>
<template>
  <section class="point-properties" aria-label="程序用点属性">
    <div class="properties-context">{{ procedure.name }}<span>{{ selected.length }} 项已选</span></div>
    <form v-if="use && draft" @submit.prevent="apply">
      <div class="properties-body">
        <header class="properties-name"><strong>{{ positionLabel(project, use.position_ref) }}</strong><span>程序用点</span></header>
        <fieldset :disabled="busy"><PointUseFields :draft="draft" /></fieldset>
        <div class="property-references"><h3>引用路径</h3><span v-for="path in paths" :key="path.id">{{ pathName(path) }}</span><span v-if="!paths.length">未用于路径</span></div>
        <p v-if="error" class="error" role="alert">{{ error }}</p>
      </div>
      <footer class="nominal-actions"><span v-if="changed" class="toolbar-start">未应用</span><button type="button" :disabled="busy || !changed" @click="reset">还原</button><button type="submit" class="primary" :disabled="busy || !changed">应用</button></footer>
    </form>
    <p v-else class="property-empty">{{ selected.length ? '选择一项查看属性' : '未选择程序用点' }}</p>
  </section>
</template>
