import { passingNames, reportingNames } from './display'
import PointChoiceEditor from './components/PointChoiceEditor.vue'

export const pointChoices = {
  passing: { '': '未指定', ...passingNames },
  reporting: { '': '未指定', ...reportingNames },
}

export function pointChoiceColumn(field, property, headerName) {
  const choices = pointChoices[property]
  return { field, headerName, width: 125, cellEditor: PointChoiceEditor,
    cellEditorParams: { choices }, valueFormatter: p => choices[p.value ?? ''] }
}
