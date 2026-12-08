<script setup>
import { computed, ref } from 'vue'
import { datasetNames, pathName } from '../display'
import UiIcon from './UiIcon.vue'
import ConstructionList from './ConstructionList.vue'
import CatalogEditor from './CatalogEditor.vue'

const props = defineProps({ project: Object, activeId: String, section: String, selection: Object, busy: Boolean })
defineEmits(['dataset', 'view', 'path', 'legs', 'object', 'catalog-updated', 'busy'])
const editor = ref(null)
const projectTarget = computed(() => ({ kind: 'project', id: props.project.id, name: props.project.name }))
const groups = computed(() => [
  ...props.project.charts.map(chart => ({ ...chart, kind: 'chart', procedures: props.project.procedures.filter(p => p.chart_id === chart.id) })),
  ...(props.project.procedures.some(p => !p.chart_id) ? [{ id: null, name: '未归入航图', procedures: props.project.procedures.filter(p => !p.chart_id) }] : []),
])
const activeProcedure = computed(() => props.project.procedures.find(p => p.id === props.activeId))
const activeChart = computed(() => props.project.charts.find(c => c.id === (activeProcedure.value?.chart_id ?? props.activeId)))
const target = procedure => ({ ...procedure, kind: 'procedure' })
</script>
<template>
  <nav class="project-contents" :aria-label="section === 'data' ? '数据目录' : '程序目录'">
    <div class="catalog-heading">
      <button class="tree-row tree-title" :title="project.name" :aria-current="activeId === 'project' ? 'page' : undefined"
        @click="$emit('view', 'project')" @contextmenu="editor.openMenu($event, projectTarget)" @keydown.f2.prevent="editor.edit('rename', projectTarget)"
        @keydown.shift.f10.prevent="editor.openMenu($event, projectTarget)"><UiIcon name="folder" /><span>{{ project.name }}</span></button>
      <button class="node-menu" aria-label="项目操作" :disabled="busy" @click="editor.openMenu($event, projectTarget)">…</button>
    </div>
    <template v-if="section === 'data'">
      <details class="project-datasets" open><summary>基础数据</summary>
        <button v-for="(name, key) in datasetNames" :key="key" class="tree-row" @click="$emit('dataset', key)"><UiIcon name="table" />{{ name }}<span class="count">{{ project.datasets[key].length }}</span></button>
      </details>
      <ConstructionList :project="project" :owner="null" :selection="selection" :busy="busy" @open="(kind, id) => $emit('object', kind, id)" />
    </template>
    <template v-if="section === 'procedure'">
      <div class="catalog-toolbar" aria-label="当前对象操作">
        <button :disabled="busy" @click="editor.edit('addChart', projectTarget)">＋ 航图</button>
        <button :disabled="!activeChart" @click="$emit('legs', activeChart.id, activeProcedure?.id)">航段</button>
        <button :disabled="!activeProcedure" @click="$emit('dataset', 'procedure_points', activeProcedure.id)">用点</button>
        <select v-if="activeProcedure?.paths.length" aria-label="点序" value=""
          @change="$emit('path', activeProcedure.id, $event.target.value); $event.target.value = ''">
          <option value="" disabled>点序…</option><option v-for="path in activeProcedure.paths" :key="path.id" :value="path.id">{{ pathName(path) }}</option>
        </select>
      </div>
      <details v-for="group in groups" :key="group.id ?? 'unassigned'" open class="chart-node">
        <summary v-if="group.id" @contextmenu="editor.openMenu($event, group)">
          <button class="node-label" :title="group.name" :aria-current="activeId === group.id ? 'page' : undefined"
            @click.stop.prevent="$emit('view', group.id)" @keydown.f2.prevent="editor.edit('rename', group)"
            @keydown.shift.f10.prevent="editor.openMenu($event, group)">{{ group.name }}<small v-if="group.number"> · {{ group.number }}</small></button>
          <button class="node-menu" :aria-label="group.name + ' 操作'" :disabled="busy" @click.stop.prevent="editor.openMenu($event, group)">…</button>
        </summary>
        <summary v-else>{{ group.name }}</summary>
        <div v-for="procedure in group.procedures" :key="procedure.id" class="procedure-row"
          @contextmenu="editor.openMenu($event, target(procedure))">
          <button class="node-label" :title="procedure.name" :aria-current="activeId === procedure.id ? 'page' : undefined"
            @click="$emit('view', procedure.id)" @keydown.f2.prevent="editor.edit('rename', target(procedure))"
            @keydown.shift.f10.prevent="editor.openMenu($event, target(procedure))">{{ procedure.name }}</button>
          <button class="node-menu" :aria-label="procedure.name + ' 操作'" :disabled="busy" @click="editor.openMenu($event, target(procedure))">…</button>
        </div>
      </details>
      <ConstructionList v-if="activeProcedure && (project.nominal_turns.some(item => item.procedure_id === activeProcedure.id) || project.wind_spirals.some(item => item.procedure_id === activeProcedure.id))"
        class="current-constructions" :project="project" :owner="activeProcedure.id" :selection="selection" :busy="busy"
        @open="(kind, id) => $emit('object', kind, id)" />
    </template>
    <CatalogEditor ref="editor" :project="project" :busy="busy" @updated="$emit('catalog-updated', $event)" @busy="$emit('busy', $event)" />
  </nav>
</template>

<style scoped>
.catalog-heading { display: flex; align-items: center; }
.catalog-heading .tree-row { padding-left: 4px; flex: 1; min-width: 0; }
.catalog-heading span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.catalog-toolbar { display: flex; flex-wrap: wrap; gap: 4px; position: sticky; top: -8px; z-index: 1; background: white; padding: 3px 0 6px; border-bottom: 1px solid var(--line); margin-bottom: 4px; }
.catalog-toolbar button { padding: 3px 7px; font-size: 12px; }
.catalog-toolbar select { width: 100%; min-width: 0; font-size: 12px; padding: 3px; }
.procedure-row { display: flex; align-items: center; padding-left: 18px; min-height: 28px; }
.procedure-row .node-label { flex: 1; min-width: 0; padding: 5px 3px; border: 0; background: transparent; text-align: left; font-size: 12px; overflow: hidden; white-space: nowrap; text-overflow: ellipsis; }
.procedure-row .node-label[aria-current="page"] { color: #0067b9; background: #e2effd; }
.current-constructions { margin-top: 10px; padding-top: 4px; border-top: 1px solid var(--line); }
.chart-node { padding-left: 2px; }
.chart-node summary { position: relative; padding-right: 25px; }
.chart-node summary .node-label { max-width: calc(100% - 18px); text-align: left; }
.node-menu { flex-shrink: 0; width: 24px; padding: 2px; border: 0; background: transparent; }
.chart-node summary .node-menu { position: absolute; right: 0; top: 2px; width: 24px; }
.node-menu:hover { background: #e2effd; }
small { font-size: inherit; color: #667586; }
</style>
