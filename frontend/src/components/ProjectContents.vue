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
      <div class="catalog-toolbar"><button :disabled="busy" @click="editor.edit('addChart', projectTarget)">＋ 航图</button></div>
      <details v-for="group in groups" :key="group.id ?? 'unassigned'" open class="chart-node">
        <summary v-if="group.id" @contextmenu="editor.openMenu($event, group)">
          <button class="node-label" :title="group.name" :aria-current="activeId === group.id ? 'page' : undefined"
            @click.stop.prevent="$emit('view', group.id)" @keydown.f2.prevent="editor.edit('rename', group)"
            @keydown.shift.f10.prevent="editor.openMenu($event, group)">{{ group.name }}<small v-if="group.number"> · {{ group.number }}</small></button>
          <button class="node-menu" :aria-label="group.name + ' 操作'" :disabled="busy" @click.stop.prevent="editor.openMenu($event, group)">…</button>
        </summary>
        <summary v-else>{{ group.name }}</summary>
        <button v-if="group.id" class="tree-row" @click="$emit('legs', group.id)"><UiIcon name="table" />航图航段</button>
        <details v-for="procedure in group.procedures" :key="procedure.id" :open="procedure.paths.length > 0 || activeId === procedure.id" class="tree-nested">
          <summary @contextmenu="editor.openMenu($event, target(procedure))">
            <button class="node-label" :title="procedure.name" :aria-current="activeId === procedure.id ? 'page' : undefined"
              @click.stop.prevent="$emit('view', procedure.id)" @keydown.f2.prevent="editor.edit('rename', target(procedure))"
              @keydown.shift.f10.prevent="editor.openMenu($event, target(procedure))">{{ procedure.name }}</button>
            <button class="node-menu" :aria-label="procedure.name + ' 操作'" :disabled="busy" @click.stop.prevent="editor.openMenu($event, target(procedure))">…</button>
          </summary>
          <button v-if="procedure.chart_id" class="tree-row" @click="$emit('legs', procedure.chart_id, procedure.id)"><UiIcon name="table" />程序航段</button>
          <button class="tree-row" @click="$emit('dataset', 'procedure_points', procedure.id)"><UiIcon name="point" />程序用点</button>
          <details v-if="procedure.paths.length" class="tree-section" open><summary>点序</summary>
            <button v-for="path in procedure.paths" :key="path.id" class="tree-row" @click="$emit('path', procedure.id, path.id)"><UiIcon name="curve" />{{ pathName(path) }}</button>
          </details>
          <ConstructionList v-if="project.nominal_turns.some(item => item.procedure_id === procedure.id) || project.wind_spirals.some(item => item.procedure_id === procedure.id)"
            :project="project" :owner="procedure.id" :selection="selection" :busy="busy" @open="(kind, id) => $emit('object', kind, id)" />
        </details>
      </details>
    </template>
    <CatalogEditor ref="editor" :project="project" :busy="busy" @updated="$emit('catalog-updated', $event)" @busy="$emit('busy', $event)" />
  </nav>
</template>

<style scoped>
.catalog-heading { display: flex; align-items: center; }
.catalog-heading .tree-row { padding-left: 4px; flex: 1; min-width: 0; }
.catalog-heading span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.catalog-toolbar { padding: 3px 0 6px; border-bottom: 1px solid var(--line); margin-bottom: 4px; }
.catalog-toolbar button { padding: 3px 7px; font-size: 12px; }
.chart-node { padding-left: 2px; }
.chart-node summary { position: relative; padding-right: 25px; }
.chart-node summary .node-label { max-width: calc(100% - 18px); text-align: left; }
.node-menu { flex-shrink: 0; width: 24px; padding: 2px; border: 0; background: transparent; }
.chart-node summary .node-menu { position: absolute; right: 0; top: 2px; width: 24px; }
.node-menu:hover { background: #e2effd; }
small { font-size: inherit; color: #667586; }
</style>
