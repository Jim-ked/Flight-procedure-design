import { computed, reactive, watch } from 'vue'

const copy = value => JSON.parse(JSON.stringify(value))
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b)

export function useObjectDrafts(objectId, object, emptyDraft) {
  const drafts = reactive({})
  function remember(id, inputs) {
    drafts[id] = { inputs: copy(inputs), original: copy(inputs) }
  }
  watch(objectId, id => {
    if (!drafts[id]) remember(id, object.value ? object.value.inputs : emptyDraft())
  }, { immediate: true })
  const draft = computed(() => drafts[objectId()].inputs)
  const changed = computed(() => !same(draft.value, drafts[objectId()].original))
  const hasChanges = computed(() => Object.values(drafts).some(item => !same(item.inputs, item.original)))
  function reset() { drafts[objectId()].inputs = copy(drafts[objectId()].original) }
  function forget(id) { delete drafts[id] }
  return { draft, changed, hasChanges, remember, reset, forget }
}
