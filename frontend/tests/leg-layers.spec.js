import { test, expect } from '@playwright/test'
import { workspaceLayers } from '../src/workspaceLayers'

 test('航图去重显示共用段，程序只显示自身引用，工程按航图分组', () => {
  const project = { charts: [{ id: 'chart', name: '人工航图名' }], procedures: [
    { id: 'a', name: '甲', chart_id: 'chart', leg_uses: [{ id: 'u1', leg_id: 'shared' }, { id: 'u2', leg_id: 'shared' }] },
    { id: 'b', name: '乙', chart_id: 'chart', leg_uses: [{ id: 'u3', leg_id: 'shared' }, { id: 'u4', leg_id: 'unique' }] },
  ], nominal_turns: [], wind_spirals: [] }
  const scene = { leg_tracks: [{ id: 'shared', chart_id: 'chart' }, { id: 'unique', chart_id: 'chart' }],
    procedure_points: { a: [], b: [] }, nominal_tracks: [], wind_spirals: [], navaids: [], fixes: [], obstacles: [], arp: {}, runways: [] }
  const tracks = view => workspaceLayers(project, scene, view).filter(l => l.dataset === 'leg_tracks')
  expect(tracks('chart')[0].items.map(i => i.id)).toEqual(['shared', 'unique'])
  expect(tracks('a')[0].items.map(i => i.id)).toEqual(['shared'])
  expect(tracks('b')[0].items.map(i => i.id)).toEqual(['shared', 'unique'])
  expect(tracks(null)[0]).toMatchObject({ group: '人工航图名', visible: false })
})

test('航段图层在现有地图显示并可隐藏', async ({ page, request }, testInfo) => {
  const project = await (await request.get('/api/project')).json()
  const scene = await (await request.get('/api/map')).json()
  project.charts = [{ id: 'display-chart', name: '显示检查', number: '', legs: [] }]
  project.procedures = []
  project.nominal_turns = []; project.wind_spirals = []; project.map_views = {}
  scene.nominal_tracks = []; scene.wind_spirals = []; scene.procedure_points = {}
  scene.leg_tracks = [{ id: 'line', chart_id: 'display-chart', label: '大地线显示算例',
    coordinates: [[0, 0], [1000, 600], [2000, 1200]], key_points: [[0, 0], [2000, 1200]],
    distance_m: 2332, initial_true_bearing_deg: 59 }]
  await page.route('**/api/project', route => route.fulfill({ json: project }))
  await page.route('**/api/map', route => route.fulfill({ json: scene }))
  const errors = []
  page.on('pageerror', e => errors.push(e.message))
  await page.goto('/')
  const tabs = page.getByRole('navigation', { name: '内容分类' })
  await tabs.getByRole('button', { name: '程序', exact: true }).click()
  await page.getByRole('navigation', { name: '程序目录' }).getByTitle('显示检查', { exact: true }).click()
  await tabs.getByRole('button', { name: '图层', exact: true }).click()
  const layer = page.getByRole('checkbox', { name: '航段大地线图层', exact: true })
  await expect(layer).toBeChecked()
  await page.getByRole('button', { name: '航段大地线', exact: true }).click()
  await page.getByRole('button', { name: '图层定位', exact: true }).click()
  await expect(page.locator('.ol-layer canvas').first()).toBeVisible()
  await page.screenshot({ path: testInfo.outputPath('leg-map.png') })
  await layer.uncheck()
  await expect(layer).not.toBeChecked()
  expect(errors).toEqual([])
})
