import { onUnmounted, ref, watch } from 'vue'
import { request } from './api'

const endpoints = {
  nominal: '/nominal-turns/preview', spiral: '/wind-spirals/preview',
  vor: '/navaid-tolerances/vor-angular/preview',
}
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
      if (current === revision) {
        const geometry = kind === 'vor'
          ? { lines: ['reference_axis', 'left_boundary', 'right_boundary'].map(key => [state.result[key].start, state.result[key].end]) }
          : state[geometryKeys[kind]]
        preview.value = { kind, result: state.result, geometry }
      }
    } catch (failure) {
      if (current === revision) error.value = failure.message
    } finally {
      if (current === revision) pending.value = false
    }
  }
  return { preview, pending, error, calculate, clear }
}
