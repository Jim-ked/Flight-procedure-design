<script setup>
import { computed, onMounted, ref } from 'vue'
import { altitudeText, positionLabel, roles, runwayRoles, passingNames, reportingNames, valueText } from '../display'
import { pointUseDraft, pointUseInput } from '../pointUse'
import PointUseFields from './PointUseFields.vue'

const props = defineProps({ project: Object, procedure: Object, selected: Object, busy: Boolean, error: String })
const emit = defineEmits(['add', 'close'])
const dialog = ref(null)
const kind = ref('point')
const source = ref('uses')
const query = ref('')
const chosen = ref(null)
const draft = ref(pointUseDraft())
const eventAltitude = ref('')
const insertion = ref(props.selected ? 'after' : 'end')

const candidates = computed(() => {
  const project = props.project
  let items
  switch (source.value) {
    case 'uses':
      items = props.procedure.point_uses.map(use => ({
        id: use.id, reference: use.position_ref, use,
        label: `${positionLabel(project, use.position_ref)} · ${roles[use.role] ?? use.role}`,
        detail: use.constraints.altitude === null ? '' : `${altitudeText(use.constraints.altitude)} m`,
      }))
      break
    case 'fixes':
      items = project.datasets.fixes.map(row => ({ id: row.id, label: row.label, reference: { kind: 'fix', id: row.id } }))
      break
    case 'navaids':
      items = project.datasets.navaids.map(row => ({ id: row.id,
        label: `${row.ident ?? row.name} · ${row.facility_type}`, reference: { kind: 'navaid', id: row.id } }))
      break
    case 'results':
      items = project.nominal_turns.filter(turn => turn.procedure_id === null || turn.procedure_id === props.procedure.id)
        .map(turn => {
          const reference = { kind: 'result', object_id: turn.id, part_key: 'turn_exit' }
          return { id: turn.id, label: positionLabel(project, reference), reference }
        })
      break
    case 'runways':
      items = project.datasets.runways.flatMap(runway => runway.directions.flatMap(direction =>
        Object.entries(runwayRoles).map(([role, label]) => ({
          id: `${runway.id}-${direction.id}-${role}`, label: `${direction.designator} ${label}`,
          reference: { kind: 'runway', id: runway.id, direction_id: direction.id, role },
        }))))
      break
    case 'airport':
      items = [{ id: 'arp', label: `${project.airport.icao} ARP`, reference: { kind: 'airport', role: 'arp' } }]
      break
  }
  return items.filter(item => item.label.toLowerCase().includes(query.value.trim().toLowerCase()))
})

function choose(candidate) {
  chosen.value = candidate
  draft.value = pointUseDraft(candidate.use)
}

function changeSource() {
  chosen.value = null
  query.value = ''
}

function submit() {
  const after = insertion.value === 'after' ? props.selected.id : null
  const body = kind.value === 'event'
    ? { event: { kind: 'altitude_event', altitude_m: Number(eventAltitude.value), relation: 'at_or_above' } }
    : source.value === 'uses' ? { point_use_id: chosen.value.id }
      : { position_ref: chosen.value.reference, use: pointUseInput(draft.value) }
  emit('add', { ...body, after_occurrence_id: after })
}

onMounted(() => dialog.value.showModal())
</script>

<template>
  <dialog ref="dialog" aria-labelledby="add-title" @cancel.prevent="!busy && $emit('close')">
    <form @submit.prevent="submit">
      <header class="dialog-header"><h2 id="add-title">添加路径项</h2>
        <button type="button" class="icon-button" aria-label="关闭添加窗口" :disabled="busy" @click="$emit('close')">×</button></header>
      <div class="dialog-body">
        <fieldset :disabled="busy">
          <div class="segmented" aria-label="路径项类型">
            <label><input v-model="kind" type="radio" value="point" />点位</label>
            <label><input v-model="kind" type="radio" value="event" />高度事件</label>
          </div>
          <template v-if="kind === 'point'">
            <div class="form-row source-controls">
              <label>选点范围<select v-model="source" @change="changeSource">
                <option value="uses">已有程序用点</option>
                <optgroup label="基础位置">
                  <option value="fixes">定位点</option><option value="navaids">导航台</option>
                  <option value="runways">跑道位置</option><option value="airport">机场 ARP</option>
                </optgroup>
                <option value="results">构造结果</option>
              </select></label>
              <label>搜索<input v-model="query" type="search" placeholder="点名或识别码" /></label>
            </div>
            <div class="candidate-list" aria-label="候选点位">
              <label v-for="candidate in candidates" :key="candidate.id" :class="{ active: chosen?.id === candidate.id }">
                <input type="radio" name="candidate" :checked="chosen?.id === candidate.id" @change="choose(candidate)" />
                <span>{{ candidate.label }}</span><small>{{ candidate.detail }}</small>
              </label>
              <p v-if="!candidates.length" class="empty">无匹配点位</p>
            </div>
            <p class="chosen-point">{{ chosen ? `已选：${chosen.label}` : '未选择点位' }}</p>
            <template v-if="source === 'uses'">
              <dl v-if="chosen" class="use-summary" aria-label="引用用点属性">
                <dt>通过方式</dt><dd>{{ passingNames[chosen.use.passing] ?? '—' }}</dd>
                <dt>报告要求</dt><dd>{{ reportingNames[chosen.use.reporting] ?? '—' }}</dd>
                <dt>高度 (m)</dt><dd>{{ altitudeText(chosen.use.constraints.altitude) }}</dd>
                <dt>最大 IAS (kt)</dt><dd>{{ valueText(chosen.use.constraints.max_ias_kt) }}</dd>
                <dt>注记</dt><dd>{{ valueText(chosen.use.annotation) }}</dd>
              </dl>
            </template>
            <PointUseFields v-else :draft="draft" />
          </template>
          <label v-else class="event-field">到达高度 (m)<input v-model="eventAltitude" type="number" step="any" required autofocus /><span class="muted">不低于</span></label>
          <label class="insertion-field">插入位置<select v-model="insertion">
            <option v-if="selected" value="after">第 {{ selected.order }} 项 {{ selected.name }} 之后</option>
            <option value="end">路径末尾</option>
          </select></label>
        </fieldset>
        <p v-if="error" class="error-message" role="alert">{{ error }}</p>
      </div>
      <footer class="dialog-footer"><button type="button" :disabled="busy" @click="$emit('close')">取消</button>
        <button class="primary" :disabled="busy || (kind === 'point' && !chosen)" type="submit">{{ busy ? '添加中…' : '添加' }}</button></footer>
    </form>
  </dialog>
</template>
