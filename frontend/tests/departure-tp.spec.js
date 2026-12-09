import { test, expect } from '@playwright/test'
import { api } from './workspace'
import { showContents } from './workspace'

const position = longitude => ({ latitude_deg: 0, longitude_deg: 117 + longitude, definition: { kind: 'coordinate' } })
const sample = { id: 'tp-project', name: 'TP 工具算例', airport: { id: 'arp', icao: 'TEST', name: '算例', arp: position(0) },
  datasets: { obstacles: [], fixes: [], navaids: [], runways: [{ id: 'r', name: '09/27', length_m: 2226.39, width_m: 45,
    positions: [{ id: 'west', position: position(0), elevation_m: 900 }, { id: 'east', position: position(0.02), elevation_m: 950 },
      { id: 'der', position: position(0.025), elevation_m: 1000 }],
    directions: [{ id: '09', designator: '09', physical_end_id: 'west', threshold_id: 'west', departure_end_id: 'der', true_bearing_deg: 90, magnetic_bearing_deg: 85 },
      { id: '27', designator: '27', physical_end_id: 'east', threshold_id: 'east', departure_end_id: 'west', true_bearing_deg: 270, magnetic_bearing_deg: 265 }] }] },
  charts: [], procedures: [] }
const tool = page => page.getByRole('region', { name: '常规离场 TP 工具' })
const marker = page => page.getByLabel('TP 图面预览', { exact: true })
async function open(page) {
  await page.goto('/')
  await page.getByRole('button', { name: '关键位置计算', exact: true }).click()
  await tool(page).getByLabel('跑道方向').selectOption({ label: '09/27 · 09' })
  await expect(tool(page).getByLabel('PDG (%)')).toHaveValue('3.3')
  await tool(page).getByLabel('目标转弯标高 (m)').fill('1120')
}

test('TP 直接采用到本图，保存并重新打开', async ({ page, request }) => {
  await request.post(api + '/project/load', { data: { ...sample, charts: [{ id: 'c', name: '离场试验图' }] } })
  await page.goto('/'); await showContents(page, '程序')
  await page.getByTitle('离场试验图', { exact: true }).click()
  await page.getByRole('button', { name: '关键位置计算', exact: true }).click()
  await tool(page).getByLabel('跑道方向').selectOption({ label: '09/27 · 09' })
  await expect(tool(page).getByLabel('PDG (%)')).toHaveValue('3.3')
  await tool(page).getByLabel('目标转弯标高 (m)').fill('1120')
  await tool(page).getByRole('button', { name: '采用到本图' }).click()
  await expect(tool(page).getByRole('button', { name: '已采用' })).toBeDisabled()
  await expect(page.getByRole('region', { name: '本图用点表' }).getByText('1 条', { exact: true })).toBeVisible()
  const table = page.getByRole('region', { name: '本图用点表' })
  await table.getByRole('checkbox').nth(1).check()
  await table.getByLabel('批量字段').selectOption('annotation')
  await table.getByLabel('批量值').fill('保留人工注记')
  await table.getByRole('button', { name: '应用到所选' }).click()
  await expect.poll(async () => (await (await request.get(api + '/charts/c/points')).json())[0].point.annotation).toBe('保留人工注记')
  await table.getByRole('button', { name: '编辑 TP' }).click()
  await expect(tool(page).getByLabel('目标转弯标高 (m)')).toHaveValue('1120')
  await tool(page).getByLabel('PDG (%)').fill('5')
  await tool(page).getByRole('button', { name: '更新本图 TP' }).click()
  await expect(tool(page).getByRole('button', { name: '已采用' })).toBeDisabled()
  const saved = await (await request.get(api + '/project/file')).json()
  expect(saved.charts[0].departure_tps).toHaveLength(1)
  expect(saved.charts[0].points[0].role).toBe('TP')
  expect(saved.charts[0].points[0].annotation).toBe('保留人工注记')
  expect(saved.charts[0].departure_tps[0].distance_m).toBeCloseTo(2300, 7)
  expect(saved.datasets.fixes).toEqual([])
  await request.post(api + '/project/load', { data: saved })
  await page.reload(); await showContents(page, '程序')
  await page.getByTitle('离场试验图', { exact: true }).click()
  await page.getByRole('navigation', { name: '程序目录' }).getByRole('button', { name: '本图用点' }).click()
  await expect(page.getByRole('region', { name: '本图用点表' }).getByText('1 条', { exact: true })).toBeVisible()
  await table.getByRole('checkbox').nth(1).check()
  await table.getByRole('button', { name: '编辑 TP' }).click()
  await expect(tool(page).getByLabel('PDG (%)')).toHaveValue('5')
  await tool(page).getByLabel('目标转弯标高 (m)').fill('1119')
  await tool(page).getByRole('button', { name: '更新本图 TP' }).click()
  await expect(tool(page).getByRole('alert')).toContainText('120 m')
  expect((await (await request.get(api + '/project')).json()).charts[0]).toEqual(saved.charts[0])
  await table.getByRole('button', { name: '移除用点' }).click()
  await expect(table.getByText('0 条', { exact: true })).toBeVisible()
  const removed = await (await request.get(api + '/project')).json()
  expect(removed.charts[0].departure_tps).toEqual([])
  expect(removed.datasets).toEqual(saved.datasets)
})

test('工具默认条件、临时图面预览、参数修改与窗格收起', async ({ page, request }, testInfo) => {
  const before = await (await request.get(api + '/project')).json()
  const errors = []; page.on('pageerror', e => errors.push(e.message))
  try {
    expect((await request.post(api + '/project/load', { data: sample })).ok()).toBe(true)
    const baseline = await (await request.get(api + '/project')).json()
    await open(page)
    await expect(tool(page).getByText('1000 m', { exact: true })).toBeVisible()
    await expect(tool(page).getByText('90°', { exact: true })).toBeVisible()
    await expect(marker(page)).not.toBeVisible()
    await tool(page).getByRole('button', { name: '计算', exact: true }).click()
    await expect(tool(page).getByText('3484.85 m', { exact: true })).toBeVisible()
    await page.getByRole('button', { name: '最大化表格', exact: true }).click()
    await tool(page).getByRole('button', { name: '定位 TP' }).click()
    await expect(page.getByRole('button', { name: '最大化表格', exact: true })).toBeVisible()
    await expect(marker(page)).toBeInViewport()
    const box = await page.locator('.map-canvas').boundingBox()
    const point = await marker(page).boundingBox()
    expect(point.x + point.width / 2).toBeCloseTo(box.x + box.width / 2, 0)
    expect(point.y + point.height / 2).toBeCloseTo(box.y + box.height / 2, 0)
    await page.setViewportSize({ width: 1024, height: 600 })
    await expect(tool(page).getByRole('button', { name: '计算', exact: true })).toBeInViewport()
    await tool(page).getByLabel('TP 计算结果').scrollIntoViewIfNeeded()
    await expect(tool(page).getByLabel('跑道方向')).toBeInViewport()
    await expect(tool(page).getByText('TP 经度', { exact: true })).toBeInViewport()
    await expect(tool(page).getByText('3484.85 m', { exact: true })).toBeInViewport()
    await page.screenshot({ path: testInfo.outputPath('tp-1024.png') })
    await page.getByRole('button', { name: '收起工具窗格' }).click()
    await expect(marker(page)).not.toBeVisible()
    await page.getByRole('button', { name: '工具箱', exact: true }).click()
    await expect(tool(page).getByLabel('目标转弯标高 (m)')).toHaveValue('1120')
    await expect(tool(page).getByText('3484.85 m', { exact: true })).toBeVisible()
    await tool(page).getByLabel('PDG (%)').fill('5')
    await expect(marker(page)).not.toBeVisible()
    await expect(tool(page).getByLabel('TP 计算结果')).toHaveCount(0)
    await tool(page).getByRole('button', { name: '计算', exact: true }).click()
    await expect(tool(page).getByText('2300.00 m', { exact: true })).toBeVisible()
    await tool(page).getByLabel('目标转弯标高 (m)').fill('1119')
    await tool(page).getByRole('button', { name: '计算', exact: true }).click()
    await expect(tool(page).getByRole('alert')).toContainText('120 m')
    await expect(marker(page)).not.toBeVisible()
    await expect(tool(page).getByRole('button', { name: '定位 TP' })).toBeDisabled()
    expect(await (await request.get(api + '/project')).json()).toEqual(baseline)
    const saved = await (await request.get(api + '/project/file')).json()
    expect(saved).toEqual(baseline)
    expect(errors).toEqual([])
  } finally { if (before) await request.post(api + '/project/load', { data: before }) }
})

test('离开工具后延迟返回的结果不重新显示', async ({ page, request }) => {
  const before = await (await request.get(api + '/project')).json()
  let release
  try {
    await request.post(api + '/project/load', { data: sample })
    await open(page)
    let received
    const held = new Promise(resolve => { release = resolve })
    const ready = new Promise(resolve => { received = resolve })
    await page.route('**/key-positions/departure-tp/preview', async route => {
      const response = await route.fetch()
      received(); await held; await route.fulfill({ response })
    })
    await tool(page).getByRole('button', { name: '计算', exact: true }).click()
    await ready
    await tool(page).getByRole('button', { name: '返回工具目录' }).click()
    release()
    await expect(page.getByRole('button', { name: '保存工程', exact: true })).toBeEnabled()
    await expect(marker(page)).not.toBeVisible()
    await page.getByRole('button', { name: '关键位置计算', exact: true }).click()
    await expect(tool(page).getByLabel('TP 计算结果')).toHaveCount(0)
  } finally {
    release?.()
    if (before) await request.post(api + '/project/load', { data: before })
  }
})
