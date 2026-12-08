<script setup>
import { computed, ref } from 'vue'
import DataTable from './DataTable.vue'
import PositionDetails from './PositionDetails.vue'
import { datasetNames, positionKinds, valueText } from '../display'

const props = defineProps({ kind: String, records: Array, selected: String })
defineEmits(['select', 'locate'])
const query = ref('')
const sortKey = ref({ obstacles: 'ident', fixes: 'label', runways: 'name', navaids: 'ident' }[props.kind])
const descending = ref(false)
const detailsOpen = ref(true)
const coordinates = [
  { key: 'latitude', label: '纬度 (°)', numeric: true },
  { key: 'longitude', label: '经度 (°)', numeric: true },
]
const columns = {
  obstacles: [
    { key: 'ident', label: '编号' }, { key: 'name', label: '名称' },
    { key: 'top_elevation_m', label: '顶标高 (m)', numeric: true }, ...coordinates,
  ],
  fixes: [{ key: 'label', label: '点名' }, ...coordinates, { key: 'basis', label: '定位依据' }],
  runways: [
    { key: 'name', label: '跑道' }, { key: 'length_m', label: '长度 (m)', numeric: true },
    { key: 'width_m', label: '宽度 (m)', numeric: true }, { key: 'directionsText', label: '方向' },
  ],
  navaids: [
    { key: 'ident', label: '识别码' }, { key: 'name', label: '名称' },
    { key: 'facility_type', label: '类型' }, { key: 'frequencyText', label: '频率' },
    { key: 'channel', label: '波道' }, ...coordinates,
  ],
}[props.kind]
const rows = computed(() => props.records.map(record => ({
  ...record,
  latitude: record.position?.latitude_deg,
  longitude: record.position?.longitude_deg,
  basis: record.position && positionKinds[record.position.definition.kind],
  directionsText: record.directions?.map(direction => direction.designator).join(' / '),
  frequencyText: record.frequency && `${record.frequency.value} ${record.frequency.unit}`,
})).filter(row => columns.some(column => String(row[column.key] ?? '').toLowerCase().includes(query.value.trim().toLowerCase())))
  .sort((a, b) => {
    const first = a[sortKey.value], second = b[sortKey.value]
    const order = typeof first === 'number' && typeof second === 'number'
      ? first - second : String(first ?? '').localeCompare(String(second ?? ''), 'zh-CN', { numeric: true })
    return descending.value ? -order : order
  }))
const record = computed(() => props.records.find(row => row.id === props.selected))
const selectedVisible = computed(() => rows.value.some(row => row.id === props.selected))

function sort(key) {
  descending.value = sortKey.value === key && !descending.value
  sortKey.value = key
}

function runwayLocations(runway, direction) {
  const entries = [
    ['入口', direction.threshold_id], ['物理端', direction.physical_end_id], ['DER', direction.departure_end_id],
  ]
  return runway.positions.filter(position => entries.some(([, id]) => id === position.id))
    .map(position => ({ ...position, label: entries.filter(([, id]) => id === position.id).map(([label]) => label).join(' / ') }))
}
</script>

<template>
  <section class="workspace-view">
    <header class="view-heading">
      <div><p class="eyebrow">基础数据</p><h1>{{ datasetNames[kind] }} <span class="tag">只读</span></h1></div>
      <div class="view-actions"><button :disabled="!record" @click="$emit('locate', record.id)">图面定位</button>
        <button :aria-pressed="detailsOpen" @click="detailsOpen = !detailsOpen">属性</button></div>
    </header>
    <div class="toolbar">
      <input v-model="query" class="search" type="search" :aria-label="`搜索${datasetNames[kind]}`" placeholder="搜索当前表" />
      <span class="muted">{{ rows.length }} / {{ records.length }} 条</span>
    </div>
    <div class="data-body" :class="{ 'with-details': detailsOpen }">
      <DataTable :columns="columns" :rows="rows" :selected="selected" :sort-key="sortKey"
        :descending="descending" @select="$emit('select', $event)" @sort="sort" />
      <aside v-if="detailsOpen" class="details" aria-label="记录属性">
        <template v-if="record">
          <h2>{{ record.label ?? record.name }}</h2>
          <template v-if="kind === 'runways'">
            <section v-for="direction in record.directions" :key="direction.id" class="detail-section">
              <h3>{{ direction.designator }}</h3>
              <dl><dt>真方位 (°)</dt><dd>{{ direction.true_bearing_deg }}</dd>
                <dt>磁方位 (°)</dt><dd>{{ direction.magnetic_bearing_deg }}</dd></dl>
              <div v-for="location in runwayLocations(record, direction)" :key="location.id">
                <h4>{{ location.label }}</h4>
                <PositionDetails :position="location.position" />
                <dl><dt>标高 (m)</dt><dd>{{ valueText(location.elevation_m) }}</dd></dl>
              </div>
            </section>
          </template>
          <template v-else>
            <PositionDetails :position="record.position" />
            <dl v-if="kind === 'obstacles'">
              <dt>顶标高 (m)</dt><dd>{{ valueText(record.top_elevation_m) }}</dd>
              <dt>地面标高 (m)</dt><dd>{{ valueText(record.ground_elevation_m) }}</dd>
              <dt>自身高度 (m)</dt><dd>{{ valueText(record.own_height_m) }}</dd>
            </dl>
            <dl v-if="kind === 'navaids'">
              <dt>台站分组</dt><dd>{{ record.facility_group }}</dd>
              <dt>DME 天线标高 (m)</dt><dd>{{ valueText(record.dme_antenna_elevation_m) }}</dd>
            </dl>
          </template>
          <section class="detail-section"><h3>来源</h3>
            <p v-for="(source, index) in record.sources" :key="index" class="source">
              {{ source.file }}<br><span class="muted">{{ source.section }} · 第 {{ source.page }} 页</span>
            </p>
          </section>
        </template>
        <p v-else class="muted empty-selection">未选中记录</p>
      </aside>
    </div>
    <footer class="view-footer">{{ record ? `已选：${record.label ?? record.ident ?? record.name}` : '未选择' }}<span v-if="record && !selectedVisible"> · 不在筛选结果中</span></footer>
  </section>
</template>
