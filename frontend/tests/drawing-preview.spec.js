import { test, expect } from '@playwright/test'
import { api, openProcedure, openWind } from './workspace'

const position = longitude_deg => ({ latitude_deg: 0, longitude_deg: 117 + longitude_deg, definition: { kind: 'coordinate' } })
const sample = { id: 'preview-project', name: '预览算例',
  airport: { id: 'arp', icao: 'TEST', name: '算例', arp: position(0) },
  datasets: { fixes: [{ id: 'a', label: 'A', position: position(0) }, { id: 'b', label: 'B', position: position(0.03) }], navaids: [], runways: [], obstacles: [] },
  charts: [{ id: 'c', name: '测试航图', points: ['a', 'b'].map(id => ({ id, position_ref: { kind: 'fix', id } })) }],
  procedures: [{ id: 'p', name: '甲程序', chart_id: 'c', kind: 'departure' }] }
const tool = page => page.getByRole('region', { name: '风螺旋工具', exact: true })
async function open(page, kind) {
  await page.goto('/'); await openProcedure(page, '甲程序'); await openWind(page, kind === 'nominal' ? '标称航迹' : '风螺旋')
  const fields = kind === 'nominal' ? ['起点', '转弯点'] : ['基准起点', '入航参考点']
  for (const [index, label] of fields.entries())
    await tool(page).getByLabel(label, { exact: true }).selectOption(JSON.stringify({ kind: 'chart_point', chart_id: 'c', point_id: index ? 'b' : 'a' }))
  for (const [label, value] of [['指示空速 IAS (kt)', '100'], ['计算高度 (m)', '1000'], ['ISA 温差 (°C)', '0'], ['坡度角 (°)', '25']])
    await tool(page).getByLabel(label, { exact: true }).fill(value)
  if (kind === 'nominal') await tool(page).getByLabel('转角 (°)', { exact: true }).fill('90')
  else await tool(page).getByLabel('风速 (kt)', { exact: true }).fill('20')
}
for (const kind of ['nominal', 'spiral']) test(`${kind} 预览不写入，修改即清除，提交后保存真实结果`, async ({ page, request }, testInfo) => {
  const before = await (await request.get(api + '/project')).json()
  const errors = []; page.on('pageerror', e => errors.push(e.message))
  try {
    await request.post(api + '/project/load', { data: sample })
    await open(page, kind)
    const baseline = await (await request.get(api + '/project')).json()
    const url = kind === 'nominal' ? 'nominal-turns' : 'wind-spirals'
    const collection = kind === 'nominal' ? 'nominal_turns' : 'wind_spirals'
    const status = page.getByRole('status').filter({ hasText: kind === 'nominal' ? '标称航迹预览' : '风螺旋预览' })
    const previewResponse = page.waitForResponse(r => r.url().endsWith(`/${url}/preview`))
    await tool(page).getByRole('button', { name: '预览', exact: true }).click()
    const calculated = await (await previewResponse).json()
    await expect(status).toBeVisible()
    await expect(tool(page).getByText('预览 · 未应用', { exact: true })).toBeVisible()
    expect(await (await request.get(api + '/project/file')).json()).toEqual(baseline)
    await page.setViewportSize({ width: 1024, height: 600 })
    await page.getByRole('button', { name: '最大化表格', exact: true }).click()
    await tool(page).getByRole('button', { name: '定位预览', exact: true }).click()
    await expect(status).toBeInViewport()
    await expect(tool(page).getByRole('button', { name: '生成', exact: true })).toBeInViewport()
    await page.screenshot({ path: testInfo.outputPath(`${kind}-preview.png`) })
    await tool(page).getByRole('button', { name: '生成', exact: true }).click()
    await expect(status).toHaveCount(0)
    await expect.poll(async () => (await (await request.get(api + '/project')).json())[collection].length).toBe(1)
    const saved = await (await request.get(api + '/project')).json()
    const { frame, ...result } = saved[collection][0].result
    const { frame: previewFrame, ...previewResult } = calculated.result
    expect(result).toEqual(previewResult)
    expect(frame.proj_definition).toBe(previewFrame.proj_definition)
    const angle = kind === 'nominal' ? '转角 (°)' : '终止参数角 (°)'
    await tool(page).getByLabel(angle, { exact: true }).fill('120')
    await tool(page).getByRole('button', { name: '预览', exact: true }).click()
    await expect(status).toBeVisible()
    expect(await (await request.get(api + '/project')).json()).toEqual(saved)
    await tool(page).getByLabel(angle, { exact: true }).fill('100')
    await expect(status).toHaveCount(0)
    await expect(tool(page).getByRole('button', { name: '定位预览', exact: true })).toBeDisabled()
    await tool(page).getByRole('button', { name: '预览', exact: true }).click()
    await expect(status).toBeVisible()
    await tool(page).getByRole('button', { name: '更新', exact: true }).click()
    await expect(status).toHaveCount(0)
    await expect.poll(async () => (await (await request.get(api + '/project')).json())[collection][0].inputs).not.toEqual(saved[collection][0].inputs)
    expect((await (await request.get(api + '/project')).json())[collection][0].id).toBe(saved[collection][0].id)
    expect(errors).toEqual([])
  } finally { if (before) await request.post(api + '/project/load', { data: before }) }
})

test('离开绘图工具后迟到的预览不显示，失败不会保留旧预览', async ({ page, request }) => {
  const before = await (await request.get(api + '/project')).json()
  let release
  try {
    await request.post(api + '/project/load', { data: sample })
    await open(page, 'nominal')
    let received
    const held = new Promise(resolve => { release = resolve })
    const ready = new Promise(resolve => { received = resolve })
    await page.route('**/nominal-turns/preview', async route => {
      const response = await route.fetch(); received(); await held; await route.fulfill({ response })
    })
    await tool(page).getByRole('button', { name: '预览', exact: true }).click(); await ready
    await tool(page).getByRole('button', { name: '返回工具目录', exact: true }).click()
    release()
    await page.unrouteAll({ behavior: 'wait' })
    await openWind(page, '标称航迹')
    await expect(page.getByText('标称航迹预览', { exact: true })).toHaveCount(0)
    await tool(page).getByRole('button', { name: '预览', exact: true }).click()
    await expect(page.getByText('标称航迹预览', { exact: true })).toBeVisible()
    await tool(page).getByLabel('转弯点', { exact: true }).selectOption(JSON.stringify({ kind: 'chart_point', chart_id: 'c', point_id: 'a' }))
    await tool(page).getByRole('button', { name: '预览', exact: true }).click()
    await expect(tool(page).getByRole('alert')).toContainText('重合')
    await expect(page.getByText('标称航迹预览', { exact: true })).toHaveCount(0)
    expect((await (await request.get(api + '/project')).json()).nominal_turns).toEqual([])
  } finally { release?.(); if (before) await request.post(api + '/project/load', { data: before }) }
})
