<script setup>
import { roles, passingNames, reportingNames } from '../display'
defineProps({ draft: Object })
</script>

<template>
  <div class="form-row use-properties">
    <label>角色<select v-model="draft.role"><option v-for="(label, code) in roles" :key="code" :value="code">{{ label }}</option></select></label>
    <label>通过方式<select v-model="draft.passing"><option value="">未指定</option><option v-for="(label, code) in passingNames" :key="code" :value="code">{{ label }}</option></select></label>
    <label>报告要求<select v-model="draft.reporting"><option value="">未指定</option><option v-for="(label, code) in reportingNames" :key="code" :value="code">{{ label }}</option></select></label>
  </div>
  <div class="form-row constraints">
    <label>高度 (m)<input v-model="draft.altitude" type="number" step="any" /></label>
    <label>高度关系<select v-model="draft.relation" :disabled="draft.altitude === ''"><option value="at">等于</option><option value="at_or_above">不低于</option><option value="at_or_below">不高于</option><option value="unknown">未确定</option></select></label>
    <label>最大 IAS (kt)<input v-model="draft.speed" type="number" min="1" step="any" /></label>
  </div>
  <label class="use-annotation">注记<input v-model="draft.annotation" /></label>
</template>
