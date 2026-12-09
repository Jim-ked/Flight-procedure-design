import { test, expect } from '@playwright/test'
import { api, openWind, showContents } from './workspace'

const sample = { id: 'grid-pick-project', name: '图面取点算例',
  airport: { id: 'arp', icao: 'TEST', name: '算例', arp: { latitude_deg: 37, longitude_deg: 81, definition: { kind: 'coordinate' } } },
  datasets: { fixes: [], navaids: [], runways: [], obstacles: [] } }
const tool = page => page.getByRole('region', { name: '风螺旋工具', exact: true })

for (const kind of ['nominal', 'spiral']) test(`${kind} 图面位置直接绘制，保存后编辑且不登记数据点`, async ({ page, request }, testInfo) => {
  const before = await (await request.get(api + '/project')).json()
  const errors = []; page.on('pageerror', error => errors.push(error.message))
  try {
    await request.post(api + '/project/load', { data: sample })
    await page.goto('/')
    await openWind(page, kind === 'nominal' ? '标称航迹' : '单螺旋')
    const form = tool(page)
    const labels = kind === 'nominal' ? ['起点', '转弯点'] : ['基准起点', '入航参考点']
    const canvas = page.locator('.map-canvas')
    const box = await canvas.boundingBox()
    const picks = []
    for (const [index, label] of labels.entries()) {
      await form.getByRole('button', { name: '图面选取' + label, exact: true }).click()
      await expect(canvas).toHaveClass(/picking-position/)
      // Away from the ARP at the centre; these are drawing coordinates, not data records.
      await canvas.click({ position: { x: box.width * (index ? 0.65 : 0.25), y: box.height * 0.3 } })
      await expect(form.getByLabel(label, { exact: true }).locator('option:checked')).toHaveText(/^E .+ \/ N .+ m$/)
      picks.push(JSON.parse(await form.getByLabel(label, { exact: true }).inputValue()))
      expect(picks[index].kind).toBe('grid_point')
      await expect(canvas).not.toHaveClass(/picking-position/)
    }
    for (const [label, value] of [['指示空速 IAS (kt)', '100'], ['计算高度 (m)', '1000'], ['ISA 温差 (°C)', '0'], ['坡度角 (°)', '25']])
      await form.getByLabel(label, { exact: true }).fill(value)
    if (kind === 'nominal') await form.getByLabel('转角 (°)', { exact: true }).fill('90')
    else await form.getByLabel('风速 (kt)', { exact: true }).fill('20')
    const url = kind === 'nominal' ? 'nominal-turns' : 'wind-spirals'
    const collection = kind === 'nominal' ? 'nominal_turns' : 'wind_spirals'
    const baseline = await (await request.get(api + '/project')).json()
    const previewResponse = page.waitForResponse(r => r.url().endsWith(`/${url}/preview`))
    await form.getByRole('button', { name: '预览', exact: true }).click()
    expect((await previewResponse).ok()).toBe(true)
    expect(await (await request.get(api + '/project')).json()).toEqual(baseline)
    const createdResponse = page.waitForResponse(r => r.url().endsWith('/' + url) && r.request().method() === 'POST')
    await form.getByRole('button', { name: '生成', exact: true }).click()
    const created = await (await createdResponse).json()
    expect(created.object.inputs.start).toEqual(picks[0])
    expect(created.object.inputs[kind === 'nominal' ? 'turn_point' : 'direction_point']).toEqual(picks[1])
    const saved = await (await request.get(api + '/project/file')).json()
    expect(saved.datasets).toEqual(baseline.datasets)
    expect(saved.charts).toEqual(baseline.charts)
    // Reopen the serialized project, including the drawing coordinates.
    expect((await request.post(api + '/project/load', { data: saved })).ok()).toBe(true)
    await page.reload()
    await showContents(page, '数据')
    await page.getByRole('navigation', { name: '数据目录' }).getByRole('button', { name: created.object.inputs.name, exact: true }).click()
    expect(JSON.parse(await form.getByLabel(labels[0], { exact: true }).inputValue())).toEqual(picks[0])
    await form.getByLabel(kind === 'nominal' ? '转角 (°)' : '终止参数角 (°)', { exact: true }).fill('120')
    const updatedResponse = page.waitForResponse(r => r.url().endsWith(`/${url}/${created.object.id}`) && r.request().method() === 'PUT')
    await form.getByRole('button', { name: '更新', exact: true }).click()
    expect((await updatedResponse).ok()).toBe(true)
    const after = await (await request.get(api + '/project')).json()
    expect(after[collection]).toHaveLength(1)
    expect(after[collection][0].inputs.start).toEqual(picks[0])
    expect(after.datasets).toEqual(baseline.datasets)
    await page.screenshot({ path: testInfo.outputPath(`${kind}-grid-picks.png`) })
    expect(errors).toEqual([])
  } finally { if (before) await request.post(api + '/project/load', { data: before }) }
})
