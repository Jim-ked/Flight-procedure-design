<script setup>
import { positionKinds, valueText } from '../display'
defineProps({ position: Object })
</script>

<template>
  <dl>
    <dt>纬度 (°)</dt><dd>{{ position.latitude_deg }}</dd>
    <dt>经度 (°)</dt><dd>{{ position.longitude_deg }}</dd>
    <dt>定位依据</dt><dd>{{ positionKinds[position.definition.kind] }}</dd>
    <template v-if="position.published.latitude_raw">
      <dt>原始纬度</dt><dd>{{ position.published.latitude_raw }}</dd>
      <dt>原始经度</dt><dd>{{ position.published.longitude_raw }}</dd>
    </template>
    <template v-if="position.definition.reference">
      <dt>参考对象</dt><dd>{{ valueText(position.definition.reference) }}</dd>
    </template>
    <template v-if="position.definition.kind === 'polar'">
      <dt>磁方位 (°)</dt><dd>{{ position.definition.magnetic_bearing_deg }}</dd>
      <dt>真方位 (°)</dt><dd>{{ position.definition.true_bearing_deg }}</dd>
      <dt>距离 (m)</dt><dd>{{ position.definition.distance_m }}</dd>
    </template>
    <template v-if="position.definition.kind === 'bearing_distance_intersection'">
      <dt>方位参考</dt><dd>{{ position.definition.bearing_reference }}</dd>
      <dt>距离参考</dt><dd>{{ position.definition.distance_reference }}</dd>
      <dt>出向磁方位 (°)</dt><dd>{{ position.definition.outbound_magnetic_deg }}</dd>
      <dt>距离 (m)</dt><dd>{{ position.definition.distance_m }}</dd>
    </template>
  </dl>
</template>
