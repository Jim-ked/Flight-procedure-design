<script setup>
import { onMounted, ref } from 'vue'
import { pathName, positionLabel } from '../display'
import { pointUseDraft, pointUseInput } from '../pointUse'
import PointUseFields from './PointUseFields.vue'

const props = defineProps({ project: Object, procedure: Object, use: Object, busy: Boolean, error: String })
defineEmits(['save', 'close'])
const dialog = ref(null)
const draft = ref(pointUseDraft(props.use))
const paths = props.procedure.paths.filter(path => path.occurrences.some(item => item.anchor.point_use_id === props.use.id))
onMounted(() => dialog.value.showModal())
</script>

<template>
  <dialog ref="dialog" aria-labelledby="edit-use-title" @cancel.prevent="!busy && $emit('close')">
    <form @submit.prevent="$emit('save', pointUseInput(draft))">
      <header class="dialog-header"><h2 id="edit-use-title">修改程序用点 · {{ positionLabel(project, use.position_ref) }}</h2>
        <button type="button" class="icon-button" aria-label="关闭修改窗口" :disabled="busy" @click="$emit('close')">×</button></header>
      <div class="dialog-body">
        <p class="use-paths">引用路径：{{ paths.length ? paths.map(pathName).join('、') : '无' }}</p>
        <fieldset :disabled="busy"><PointUseFields :draft="draft" /></fieldset>
        <p v-if="error" class="error-message" role="alert">{{ error }}</p>
      </div>
      <footer class="dialog-footer"><button type="button" :disabled="busy" @click="$emit('close')">取消</button>
        <button class="primary" :disabled="busy" type="submit">确定</button></footer>
    </form>
  </dialog>
</template>
