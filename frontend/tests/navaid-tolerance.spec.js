import { test, expect } from '@playwright/test'
import { api, openData, openProcedure } from './workspace'

const position = lon => ({ latitude_deg: 37, longitude_deg: lon, definition: { kind: 'coordinate' } })
const sample = { id: 'vor-preview', name: '容差算例',
  airport: { id: 'arp', icao: 'TEST', name: '算例', arp: position(117) },
  datasets: { obstacles: [], runways: [],
    fixes: [{ id: 'same', label: '同址点', position: position(117) }, { id: 't', label: '目标点', position: position(117.1) }],
    navaids: ['VOR/DME', 'DME', 'LOC'].map((type, i) => ({ id: 'n' + i, ident: 'N' + i, name: type, facility_type: type, facility_group: 'test', position: position(117 + i * 0.02) })) },
  charts: [{ id: 'c', name: '算例航图', points: [{ id: 't', position_ref: { kind: 'fix', id: 't' } }] }],
  procedures: [{ id: 'p', name: '甲程序', chart_id: 'c', kind: 'departure' }] }
const target = JSON.stringify({ kind: 'chart_point', chart_id: 'c', point_id: 't' })
const tool = page => page.getByRole('region', { name: '导航设施定位容差工具', exact: true })
const status = page => page.getByRole('status').filter({ hasText: 'VOR 角容差预览' })
const output = page => tool(page).getByLabel('角容差预览结果')
async function open(page) {
  await page.goto('/'); await openProcedure(page, '甲程序')
  await page.getByRole('button', { name: '导航设施定位容差', exact: true }).click()
}
async function fill(page) {
  await tool(page).getByLabel('导航台', { exact: true }).selectOption('n0')
  await tool(page).getByLabel('目标位置', { exact: true }).selectOption(target)
  await tool(page).getByLabel('航迹引导', { exact: true }).selectOption({ label: '提供航迹引导' })
}
async function preview(page) {
  const response = page.waitForResponse(r => r.url().endsWith('/navaid-tolerances/vor-angular/preview'))
  await tool(page).getByRole('button', { name: '预览', exact: true }).click()
  const received = await response
  expect(received.status()).toBe(200)
  await expect(status(page)).toBeVisible()
  return received.json()
}
let previous
test.beforeEach(async ({ request }) => {
  previous = await (await request.get(api + '/project')).json()
  await request.post(api + '/project/load', { data: sample })
})
test.afterEach(async ({ request }) => { if (previous) await request.post(api + '/project/load', { data: previous }) })

test('同栏预览区分引导用途，不写入，收起即清除且保留本次输入', async ({ page, request }, testInfo) => {
  const errors = []; page.on('pageerror', e => errors.push(e.message))
  await open(page)
  const baseline = await (await request.get(api + '/project/file')).json()
  await expect(tool(page).getByLabel('导航台', { exact: true }).locator('option')).toHaveCount(2)
  await expect(tool(page).getByRole('button', { name: '预览', exact: true })).toBeDisabled()
  await fill(page)
  const state = await preview(page)
  expect(state.inputs.station).toEqual({ kind: 'navaid', id: 'n0' })
  expect(state.inputs.target).toEqual(JSON.parse(target))
  expect(state.inputs.provides_track_guidance).toBe(true)
  await expect(output(page)).toContainText('±5.2°')
  await tool(page).getByLabel('航迹引导', { exact: true }).selectOption({ label: '不提供航迹引导' })
  await expect(status(page)).toHaveCount(0)
  await expect(tool(page).getByRole('button', { name: '定位预览' })).toBeDisabled()
  expect((await preview(page)).inputs.provides_track_guidance).toBe(false)
  await expect(output(page)).toContainText('±4.5°')
  await page.setViewportSize({ width: 1024, height: 600 })
  await page.getByRole('button', { name: '最大化表格', exact: true }).click()
  await tool(page).getByRole('button', { name: '定位预览' }).click()
  await expect(status(page)).toBeInViewport()
  await expect(tool(page).getByRole('button', { name: '预览', exact: true })).toBeInViewport()
  await expect(output(page)).toBeInViewport()
  await page.screenshot({ path: testInfo.outputPath('vor-1024.png') })
  await page.getByRole('button', { name: '收起工具窗格' }).click()
  await expect(status(page)).toHaveCount(0)
  await page.getByRole('button', { name: '工具箱', exact: true }).click()
  await expect(tool(page).getByLabel('导航台', { exact: true })).toHaveValue('n0')
  await expect(output(page)).toHaveCount(0)
  expect(await (await request.get(api + '/project/file')).json()).toEqual(baseline)
  expect(errors).toEqual([])
})

test('导航台槽拒绝同址点和 DME，目标按明确槽位从表格与图面选取', async ({ page }) => {
  await open(page)
  await openData(page, '定位点')
  await page.getByRole('radio', { name: '选择 同址点', exact: true }).check()
  await expect(tool(page).getByLabel('导航台', { exact: true })).toHaveValue('')
  await tool(page).getByRole('button', { name: '图面选取导航台' }).click()
  await page.getByRole('radio', { name: '选择 目标点', exact: true }).check()
  await page.getByRole('radio', { name: '选择 同址点', exact: true }).check()
  await expect(tool(page).getByRole('alert')).toContainText('VOR 或 VOR/DME')
  await openData(page, '导航台')
  await page.getByRole('radio', { name: '选择 DME', exact: true }).check()
  await expect(tool(page).getByLabel('导航台', { exact: true })).toHaveValue('')
  await page.getByRole('radio', { name: '选择 VOR/DME', exact: true }).check()
  await expect(tool(page).getByLabel('导航台', { exact: true })).toHaveValue('n0')
  await openProcedure(page, '甲程序')
  await page.getByRole('navigation', { name: '程序目录' }).getByRole('button', { name: '本图用点', exact: true }).click()
  const table = page.getByRole('region', { name: '本图用点表' })
  await table.getByRole('checkbox').nth(1).check()
  await expect(tool(page).getByLabel('目标位置', { exact: true })).toHaveValue('')
  await table.getByRole('checkbox').nth(1).uncheck()
  await tool(page).getByRole('button', { name: '图面选取目标位置' }).click()
  await table.getByRole('checkbox').nth(1).check()
  await expect(tool(page).getByLabel('目标位置', { exact: true })).toHaveValue(target)
  await table.getByRole('button', { name: '定位', exact: true }).click()
  await tool(page).getByLabel('目标位置', { exact: true }).selectOption(JSON.stringify({ kind: 'fix', id: 'same' }))
  await tool(page).getByRole('button', { name: '图面选取目标位置' }).click()
  const canvas = page.locator('.map-canvas'), box = await canvas.boundingBox()
  await canvas.click({ position: { x: box.width / 2, y: box.height / 2 } })
  await expect(tool(page).getByLabel('目标位置', { exact: true })).toHaveValue(target)
})

test('迟到响应、切换视图和重合点错误不会留下旧预览', async ({ page, request }) => {
  await open(page); await fill(page)
  const baseline = await (await request.get(api + '/project')).json()
  let release, received
  const held = new Promise(resolve => { release = resolve }), ready = new Promise(resolve => { received = resolve })
  try {
    await page.route('**/navaid-tolerances/vor-angular/preview', async route => { const response = await route.fetch(); received(); await held; await route.fulfill({ response }) })
    await tool(page).getByRole('button', { name: '预览', exact: true }).click(); await ready
    await tool(page).getByLabel('航迹引导', { exact: true }).selectOption({ label: '不提供航迹引导' })
    release(); await page.unrouteAll({ behavior: 'wait' })
    await expect(status(page)).toHaveCount(0)
    await preview(page)
    await tool(page).getByLabel('目标位置', { exact: true }).selectOption(JSON.stringify({ kind: 'fix', id: 'same' }))
    await tool(page).getByRole('button', { name: '预览', exact: true }).click()
    await expect(tool(page).getByRole('alert')).toContainText('重合')
    await expect(status(page)).toHaveCount(0)
    await fill(page); await preview(page)
    await page.getByRole('button', { name: '关闭图面 甲程序', exact: true }).click()
    await expect(status(page)).toHaveCount(0)
    await expect(tool(page).getByLabel('导航台', { exact: true })).toHaveValue('')
    await expect(tool(page).getByLabel('目标位置', { exact: true })).toHaveValue('')
    expect(await (await request.get(api + '/project')).json()).toEqual(baseline)
  } finally { release?.(); await page.unrouteAll({ behavior: 'wait' }) }
})
