<script setup>
import { computed, ref } from 'vue'
import UiIcon from './UiIcon.vue'
defineEmits(['open'])
const query = ref('')
const groups = [
  ['通用计算与构造', ['坐标转换', '关键位置计算', '导航设施定位容差', 'PBN 定位容差', '风螺旋']],
  ['常规导航及传统程序方法', ['常规离场', '常规进场', '非精密进近', '传统等待模板', 'DME 弧', '精密进近', '盘旋进近']],
  ['PBN 专用方法', ['PBN 直线', '旁切转弯', '飞越与 DF 转弯', 'RF 航段', 'PBN 离场', 'PBN 进场', 'RNP 进近', 'RNAV 等待']],
  ['独立障碍评价与区域高度', ['主副区障碍评价', '转弯区障碍评价', 'MSA / TAA']],
  ['图面辅助', ['图符与注记', '距离圆', '跑道延长线', '定宽框', '扩张角线', '指定角圆弧']],
]
const filtered = computed(() => groups.map(([name, tools]) => [name, tools.filter(tool => tool.toLowerCase().includes(query.value.toLowerCase()))]).filter(([, tools]) => tools.length))
</script>
<template>
  <section class="tool-catalog" aria-label="工具目录">
    <div class="pane-search"><UiIcon name="search" /><input v-model="query" type="search" aria-label="查找工具" placeholder="查找工具" /></div>
    <div class="catalog-tree">
      <details v-for="([name, tools], index) in filtered" :key="name" :open="index === 0 || !!query">
        <summary><UiIcon name="tools" />{{ name }}</summary>
        <button v-for="tool in tools" :key="tool" class="tree-row tool-row" :disabled="tool !== '风螺旋'"
          :title="tool === '风螺旋' ? '打开风螺旋' : '尚未接入'" @click="$emit('open')"><UiIcon name="hammer" />{{ tool }}</button>
      </details>
    </div>
  </section>
</template>
