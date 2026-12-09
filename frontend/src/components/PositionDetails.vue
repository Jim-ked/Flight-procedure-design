<script setup>
defineProps({ position: Object, xy: Array })
</script>

<template>
  <dl>
    <dt>X / E (m)</dt><dd>{{ xy[0].toFixed(2) }}</dd>
    <dt>Y / N (m)</dt><dd>{{ xy[1].toFixed(2) }}</dd>
  </dl>
  <details>
    <summary>经纬度</summary>
    <dl>
    <dt>纬度 (°)</dt><dd>{{ position.latitude_deg }}</dd>
    <dt>经度 (°)</dt><dd>{{ position.longitude_deg }}</dd>
    </dl>
  </details>
</template>
