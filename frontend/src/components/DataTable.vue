<script setup>
import { nextTick, ref, watch } from 'vue'
import { valueText } from '../display'

const props = defineProps({ columns: Array, rows: Array, selected: String, sortKey: String, descending: Boolean })
defineEmits(['select', 'sort'])
const container = ref(null)
watch([() => props.selected, () => props.rows], async () => {
  await nextTick()
  const row = container.value.querySelector('tr.selected')
  if (row) container.value.scrollTop = Math.max(0, row.offsetTop - 38)
}, { immediate: true })
</script>

<template>
  <div ref="container" class="table-scroll">
    <table>
      <thead><tr>
        <th class="select-cell"><span class="sr-only">选择</span></th>
        <th v-for="column in columns" :key="column.key" :class="{ numeric: column.numeric }"
          :aria-sort="sortKey === column.key ? (descending ? 'descending' : 'ascending') : undefined">
          <button v-if="sortKey !== undefined" class="column-sort" @click="$emit('sort', column.key)">
            {{ column.label }}<span v-if="sortKey === column.key">{{ descending ? ' ↓' : ' ↑' }}</span>
          </button>
          <template v-else>{{ column.label }}</template>
        </th>
      </tr></thead>
      <tbody>
        <tr v-for="row in rows" :key="row.id" :class="{ selected: selected === row.id }"
          @click="$emit('select', row.id)">
          <td class="select-cell"><input type="radio" :checked="selected === row.id"
            :aria-label="`选择 ${row.name ?? row.label ?? row.ident}`"
            @change="$emit('select', row.id)" /></td>
          <td v-for="column in columns" :key="column.key" :class="{ numeric: column.numeric }">
            {{ column.decimals === undefined ? valueText(row[column.key]) : row[column.key].toFixed(column.decimals) }}
          </td>
        </tr>
        <tr v-if="!rows.length"><td :colspan="columns.length + 1" class="empty">无记录</td></tr>
      </tbody>
    </table>
  </div>
</template>
