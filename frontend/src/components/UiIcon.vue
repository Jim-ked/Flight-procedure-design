<script setup>
defineProps({ name: String })
const paths = {
  save: 'M4 3h13l4 4v14H3V3h1m3 0v6h10V3M7 21v-8h10v8',
  table: 'M3 4h18v16H3zM3 9h18M3 14h18M9 4v16',
  layers: 'm2 8 10-5 10 5-10 5zM2 12l10 5 10-5M2 16l10 5 10-5',
  folder: 'M3 6h7l2 2h9v12H3zM3 6V4h7l2 2',
  tools: 'M4 8h16v12H4zM8 8V5h8v3M4 12h16M10 11v3h4v-3',
  select: 'M5 3v17l5-5 4 7 3-2-4-7h7z',
  locate: 'M12 2v4m0 12v4M2 12h4m12 0h4M19 12a7 7 0 1 1-14 0 7 7 0 0 1 14 0',
  fit: 'M8 3H3v5m13-5h5v5M3 16v5h5m8 0h5v-5M8 12h8m-4-4v8',
  curve: 'M3 19C3 7 21 21 21 4M3 15v4h4m10-15h4v4',
  search: 'M16 16l5 5M18 10a8 8 0 1 1-16 0 8 8 0 0 1 16 0',
  close: 'm6 6 12 12M6 18 18 6',
  back: 'm10 4-8 8 8 8M2 12h20',
  pane: 'M3 4h18v16H3zM16 4v16',
  expand: 'M9 3H3v6m12-6h6v6M3 15v6h6m12-6v6h-6',
  point: 'm12 3 9 9-9 9-9-9z',
  hammer: 'm14 4 6 6-3 3-6-6zM12 8 3 17l4 4 9-9',
}
</script>
<template><svg class="ui-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path :d="paths[name]" /></svg></template>
