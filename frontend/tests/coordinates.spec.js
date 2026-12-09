import { test, expect } from '@playwright/test'
import { api, openProcedure } from './workspace'

const position = longitude_deg => ({ latitude_deg: 0, longitude_deg: 117 + longitude_deg, definition: { kind: 'coordinate' } })
const sample = { id: 'coordinates', name: '坐标工具算例',
  airport: { id: 'arp', icao: 'TEST', name: '算例', arp: position(0) },
  datasets: { fixes: [{ id: 'a', label: 'A', position: position(0) }, { id: 'b', label: 'B', position: position(0.03) }], navaids: [], runways: [], obstacles: [] },
  charts: [{ id: 'c', name: '测试航图', points: ['a', 'b'].map(id => ({ id, position_ref: { kind: 'fix', id } })) }],
  procedures: [{ id: 'p', name: '甲程序', chart_id: 'c', kind: 'departure' }] }
const tool = page => page.getByRole('region', { name: '坐标转换工具', exact: true })
const output = page => tool(page).getByLabel('坐标计算结果')
async function open(page) {
  await page.goto('/'); await openProcedure(page, '甲程序')
  await page.getByRole('button', { name: '坐标转换', exact: true }).click()
}
async function method(page, key) { await tool(page).getByLabel('计算方式').selectOption('coordinates.' + key) }
async function coordinate(page, slot, lat, lon) {
  await tool(page).getByLabel(slot + '输入方式').selectOption('coordinate')
  await tool(page).getByLabel(slot + '纬度 (°)', { exact: true }).fill(String(lat))
  await tool(page).getByLabel(slot + '经度 (°)', { exact: true }).fill(String(lon))
}
async function calculate(page, path) {
  const response = page.waitForResponse(r => r.url().endsWith('/coordinates/' + path))
  await tool(page).getByRole('button', { name: '计算', exact: true }).click()
  const received = await response
  expect(received.status()).toBe(200)
  await expect(output(page)).toBeVisible()
  return received.json()
}

test('坐标四动作保持输入精度、区分方位和距离且不写入项目', async ({ page, request }, testInfo) => {
  const before = await (await request.get(api + '/project')).json()
  const errors = []; page.on('pageerror', e => errors.push(e.message))
  try {
    await request.post(api + '/project/load', { data: sample }); await open(page)
    const baseline = await (await request.get(api + '/project/file')).json()
    const lat = 0.123456789123, lon = 117.234567891234
    await coordinate(page, '位置', lat, lon)
    const sent = page.waitForRequest(r => r.url().endsWith('/coordinates/projection-forward'))
    const local = await calculate(page, 'projection-forward')
    expect((await sent).postDataJSON().position).toEqual({ kind: 'coordinate', latitude_deg: lat, longitude_deg: lon })
    await method(page, 'projection_inverse')
    await expect(output(page)).toHaveCount(0)
    await tool(page).getByLabel('东坐标 E (m)').fill(String(local.xy[0]))
    await tool(page).getByLabel('北坐标 N (m)').fill(String(local.xy[1]))
    const reverse = await calculate(page, 'projection-inverse')
    expect(reverse.position.latitude_deg).toBeCloseTo(lat, 10)
    expect(reverse.position.longitude_deg).toBeCloseTo(lon, 10)
    await method(page, 'geodesic_direct')
    await coordinate(page, '起算点', 0, 0)
    await tool(page).getByLabel('真方位 (°)').fill('90')
    await tool(page).getByLabel('椭球面距离 (m)').fill('1852')
    const direct = await calculate(page, 'geodesic-direct')
    expect(direct.end.longitude_deg).toBeCloseTo(1852 / 6378137 * 180 / Math.PI, 10)
    await method(page, 'geodesic_inverse')
    await coordinate(page, '起点', 0, 0); await coordinate(page, '终点', direct.end.latitude_deg, direct.end.longitude_deg)
    const inverse = await calculate(page, 'geodesic-inverse')
    expect(inverse.true_bearing_deg).toBeCloseTo(90, 8); expect(inverse.distance_m).toBeCloseTo(1852, 6)
    await page.setViewportSize({ width: 1024, height: 600 })
    await output(page).scrollIntoViewIfNeeded()
    await expect(tool(page).getByRole('button', { name: '计算', exact: true })).toBeInViewport()
    await page.screenshot({ path: testInfo.outputPath('coordinates-1024.png') })
    await tool(page).getByLabel('终点经度 (°)').fill('0')
    await expect(output(page)).toHaveCount(0)
    await calculate(page, 'geodesic-inverse')
    await expect(output(page)).toContainText('无方向（重合点）')
    await method(page, 'geodesic_direct')
    await tool(page).getByLabel('真方位 (°)').fill('360')
    await tool(page).getByRole('button', { name: '计算', exact: true }).click()
    await expect(tool(page).getByRole('alert')).toContainText('422')
    expect(await (await request.get(api + '/project/file')).json()).toEqual(baseline)
    expect(errors).toEqual([])
  } finally { if (before) await request.post(api + '/project/load', { data: before }) }
})

test('坐标工具按明确槽位从本图表格与图面取点', async ({ page, request }) => {
  const before = await (await request.get(api + '/project')).json()
  try {
    await request.post(api + '/project/load', { data: sample }); await open(page); await method(page, 'geodesic_inverse')
    await page.getByRole('navigation', { name: '程序目录' }).getByRole('button', { name: '本图用点', exact: true }).click()
    const table = page.getByRole('region', { name: '本图用点表' })
    await table.getByRole('checkbox').nth(1).check()
    await expect(tool(page).getByLabel('起点', { exact: true })).toHaveValue('')
    await table.getByRole('checkbox').nth(1).uncheck()
    await tool(page).getByRole('button', { name: '图面选取起点', exact: true }).click()
    await table.getByRole('checkbox').nth(1).check()
    await expect(tool(page).getByLabel('起点', { exact: true })).toHaveValue(JSON.stringify({ kind: 'chart_point', chart_id: 'c', point_id: 'a' }))
    await table.getByRole('checkbox').nth(1).uncheck(); await table.getByRole('checkbox').nth(2).check()
    await table.getByRole('button', { name: '定位', exact: true }).click()
    await tool(page).getByRole('button', { name: '图面选取终点', exact: true }).click()
    const canvas = page.locator('.map-canvas'), box = await canvas.boundingBox()
    await canvas.click({ position: { x: box.width / 2, y: box.height / 2 } })
    await expect(tool(page).getByLabel('终点', { exact: true })).toHaveValue(JSON.stringify({ kind: 'chart_point', chart_id: 'c', point_id: 'b' }))
    const result = await calculate(page, 'geodesic-inverse')
    expect(result.distance_m).toBeCloseTo(0.03 * Math.PI / 180 * 6378137, 6)
    await page.getByRole('button', { name: '收起工具窗格' }).click()
    await page.getByRole('button', { name: '工具箱', exact: true }).click()
    await expect(output(page)).toHaveCount(0)
    await expect(tool(page).getByLabel('终点', { exact: true })).toHaveValue(JSON.stringify({ kind: 'chart_point', chart_id: 'c', point_id: 'b' }))
  } finally { if (before) await request.post(api + '/project/load', { data: before }) }
})

test('修改输入使迟到响应失效，离开坐标工具清除结果', async ({ page, request }) => {
  const before = await (await request.get(api + '/project')).json()
  let release
  try {
    await request.post(api + '/project/load', { data: sample }); await open(page)
    const baseline = await (await request.get(api + '/project')).json()
    await coordinate(page, '位置', 0, 118)
    let received
    const held = new Promise(resolve => { release = resolve }), ready = new Promise(resolve => { received = resolve })
    await page.route('**/coordinates/projection-forward', async route => { const response = await route.fetch(); received(); await held; await route.fulfill({ response }) })
    await tool(page).getByRole('button', { name: '计算', exact: true }).click(); await ready
    await tool(page).getByLabel('位置经度 (°)').fill('119')
    release(); await page.unrouteAll({ behavior: 'wait' })
    await expect(output(page)).toHaveCount(0)
    await calculate(page, 'projection-forward')
    await tool(page).getByRole('button', { name: '返回工具目录', exact: true }).click()
    await page.getByRole('button', { name: '坐标转换', exact: true }).click()
    await expect(output(page)).toHaveCount(0)
    expect(await (await request.get(api + '/project')).json()).toEqual(baseline)
  } finally { release?.(); if (before) await request.post(api + '/project/load', { data: before }) }
})
