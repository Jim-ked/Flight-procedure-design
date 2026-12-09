import { computed, reactive, watch } from 'vue'

const copy = value => JSON.parse(JSON.stringify(value))
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b)

export function useObjectDrafts(objectId, object, emptyDraft) {
  const drafts = reactive({})
  function remember(id, inputs, initialized = true) {
    drafts[id] = { inputs: copy(inputs), original: copy(inputs), initialized }
  }
  watch(objectId, id => {
    if (!drafts[id]) remember(id, object.value ? object.value.inputs : emptyDraft(), Boolean(object.value))
  }, { immediate: true })
  const draft = computed(() => drafts[objectId()].inputs)
  const changed = computed(() => !same(draft.value, drafts[objectId()].original))
  const hasChanges = computed(() => Object.values(drafts).some(item => !same(item.inputs, item.original)))
  function reset() { drafts[objectId()].inputs = copy(drafts[objectId()].original) }
  function forget(id) { delete drafts[id] }
  function initialize(values) {
    const item = drafts[objectId()]
    if (item.initialized) return
    for (const key of Object.keys(item.inputs)) if (key in values) item.inputs[key] = copy(values[key])
    item.initialized = true
  }
  return { draft, changed, hasChanges, remember, reset, forget, initialize }
}
