<script setup>
defineProps({ position: Object })
</script>

<template>
  <dl>
    <dt>纬度 (°)</dt><dd>{{ position.latitude_deg }}</dd>
    <dt>经度 (°)</dt><dd>{{ position.longitude_deg }}</dd>
  </dl>
</template>
