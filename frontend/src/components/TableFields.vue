<script setup>
import { computed, ref, watch } from 'vue'
const props = defineProps({ fields: Array, protectedNames: Array, busy: Boolean, importMode: Boolean })
const emit = defineEmits(['save', 'cancel', 'change'])
const draft = ref([])
watch(() => props.fields, fields => { draft.value = fields.map(f => ({ ...f, original: f.name })) }, { immediate: true })
const deleted = computed(() => props.fields.filter(f => !draft.value.some(d => d.original === f.name)).map(f => f.name))
function value() {
  return { fields: draft.value.map(({ original, ...field }) => field),
    renames: Object.fromEntries(draft.value.filter(f => f.original && f.original !== f.name).map(f => [f.original, f.name])), deleted: deleted.value }
}
function changed() { emit('change', value()) }
function add() { draft.value.push({ original: '', name: '', alias: '', type: 'text', nullable: true, max_length: null, unit: '', decimals: null }); changed() }
defineExpose({ value })
</script>
<template>
  <section class="field-view" aria-label="字段设计">
    <div v-if="!importMode" class="attribute-tools"><button :disabled="busy" @click="add">新增字段</button><span>{{ draft.length }} 个字段</span></div>
    <fieldset class="field-scroll" :disabled="busy"><table><thead><tr><th>字段名</th><th>显示名称</th><th>类型</th><th>可空</th><th>文本长度</th><th>单位</th><th>小数位</th><th v-if="!importMode"></th></tr></thead>
      <tbody><tr v-for="(field, index) in draft" :key="index">
        <td><input v-model="field.name" :aria-label="`字段名 ${index + 1}`" :disabled="importMode || protectedNames.includes(field.original)" @input="changed" /></td>
        <td><input v-model="field.alias" :aria-label="`显示名称 ${index + 1}`" @input="changed" /></td>
        <td><select v-model="field.type" :aria-label="`字段类型 ${index + 1}`" :disabled="protectedNames.includes(field.original)" @change="changed"><option disabled value="">选择类型</option><option value="text">文本</option><option value="int32">整型</option><option value="float32">单精度</option><option value="float64">双精度</option></select></td>
        <td><input v-model="field.nullable" type="checkbox" :aria-label="`允许空值 ${index + 1}`" :disabled="protectedNames.includes(field.original)" @change="changed" /></td>
        <td><input :value="field.max_length" type="number" min="1" :aria-label="`文本长度 ${index + 1}`" :disabled="field.type !== 'text'" @input="field.max_length = $event.target.value === '' ? null : Number($event.target.value); changed()" /></td>
        <td><input v-model="field.unit" :aria-label="`单位 ${index + 1}`" :disabled="protectedNames.includes(field.original)" @input="changed" /></td>
        <td><input :value="field.decimals" type="number" min="0" max="15" :aria-label="`小数位 ${index + 1}`" :disabled="!field.type.startsWith('float')" @input="field.decimals = $event.target.value === '' ? null : Number($event.target.value); changed()" /></td>
        <td v-if="!importMode"><button :disabled="protectedNames.includes(field.original)" :aria-label="`删除字段 ${field.alias || index + 1}`" @click="draft.splice(index, 1); changed()">×</button></td>
      </tr></tbody></table></fieldset>
    <footer v-if="!importMode" class="field-actions"><button :disabled="busy" @click="$emit('cancel')">取消</button><button class="primary" :disabled="busy" @click="$emit('save', value())">保存字段</button></footer>
  </section>
</template>
<style scoped>
.field-view { display:flex; flex-direction:column; flex:1; min-height:0; overflow:hidden; }
.field-scroll { flex:1; overflow:auto; border:0; margin:0; padding:0; min-width:0; } table { border-collapse:collapse; font-size:12px; width:100%; }
th { position:sticky; top:0; background:#eef2f6; z-index:1; text-align:left; font-weight:normal; }
td,th { border:1px solid #d5dce4; padding:3px 4px; white-space:nowrap; }
td input:not([type=checkbox]) { width:110px; min-width:0; border:1px solid transparent; padding:3px; }
td:nth-child(n+5) input { width:65px; } td select { width:85px; }
input:focus { border-color:#1676ba !important; } .field-actions { display:flex; justify-content:flex-end; padding:6px; gap:6px; border-top:1px solid #ccd5de; }
</style>
