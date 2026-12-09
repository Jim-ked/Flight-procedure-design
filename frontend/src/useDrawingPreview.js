import { onUnmounted, ref, watch } from 'vue'
import { request } from './api'

const endpoints = { nominal: '/nominal-turns/preview', spiral: '/wind-spirals/preview' }
const geometryKeys = { nominal: 'map_track', spiral: 'map_spiral' }

export function useDrawingPreview(context) {
  const preview = ref(null), pending = ref(false), error = ref('')
  let revision = 0
  function clear() {
    revision++
    preview.value = null; pending.value = false; error.value = ''
  }
  watch(context, clear, { deep: true, flush: 'post' })
  onUnmounted(clear)
  async function calculate() {
    clear()
    const current = revision
    const { kind, inputs } = context.value
    pending.value = true
    try {
      const state = await request(endpoints[kind], 'POST', inputs)
      if (current === revision) preview.value = { kind, result: state.result, geometry: state[geometryKeys[kind]] }
    } catch (failure) {
      if (current === revision) error.value = failure.message
    } finally {
      if (current === revision) pending.value = false
    }
  }
  return { preview, pending, error, calculate, clear }
}
