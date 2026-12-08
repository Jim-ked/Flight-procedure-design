<script setup>
import { computed, onMounted, ref } from 'vue'
import { altitudeText, positionLabel, roles, runwayRoles } from '../display'

const props = defineProps({ project: Object, procedure: Object, selected: Object, busy: Boolean, error: String })
const emit = defineEmits(['add', 'close'])
const dialog = ref(null)
const kind = ref('point')
const source = ref('uses')
const query = ref('')
const chosen = ref(null)
const role = ref('waypoint')
const passing = ref('')
const altitude = ref('')
const relation = ref('at')
const speed = ref('')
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
  role.value = candidate.use?.role ?? 'waypoint'
  passing.value = candidate.use?.passing ?? ''
  altitude.value = candidate.use?.constraints.altitude?.value_m ?? ''
  relation.value = candidate.use?.constraints.altitude?.relation ?? 'at'
  speed.value = candidate.use?.constraints.max_ias_kt ?? ''
}

function changeSource() {
  chosen.value = null
  query.value = ''
}

function submit() {
  const after = insertion.value === 'after' ? props.selected.id : null
  const body = kind.value === 'event'
    ? { event: { kind: 'altitude_event', altitude_m: Number(eventAltitude.value), relation: 'at_or_above' } }
    : { position_ref: chosen.value.reference, use: {
      role: role.value, passing: passing.value || null,
      constraints: { altitude: altitude.value === '' ? null : { value_m: Number(altitude.value), relation: relation.value },
        max_ias_kt: speed.value === '' ? null : Number(speed.value) },
    } }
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
              <label>点位来源<select v-model="source" @change="changeSource">
                <option value="uses">程序已用点</option><option value="fixes">定位点</option>
                <option value="navaids">导航台</option><option value="runways">跑道位置</option><option value="airport">机场 ARP</option>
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
            <div class="form-row">
              <label>角色<select v-model="role"><option v-for="(label, code) in roles" :key="code" :value="code">{{ label }}</option></select></label>
              <label>通过方式<select v-model="passing"><option value="">未指定</option><option value="fly_by">旁切</option><option value="fly_over">飞越</option></select></label>
            </div>
            <div class="form-row constraints">
              <label>高度 (m)<input v-model="altitude" type="number" step="any" /></label>
              <label>高度关系<select v-model="relation" :disabled="altitude === ''"><option value="at">等于</option><option value="at_or_above">不低于</option><option value="at_or_below">不高于</option><option value="unknown">未确定</option></select></label>
              <label>最大 IAS (kt)<input v-model="speed" type="number" min="1" step="any" /></label>
            </div>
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
