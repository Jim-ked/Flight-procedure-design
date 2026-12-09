import { test, expect } from '@playwright/test'
import { api, openProcedure, openWind } from './workspace'

test('基础表、本图用点和绘图选点使用同一 XY，无逐点转换操作', async ({ page, request }, info) => {
  const before = await (await request.get(api + '/project')).json()
  const position = longitude_deg => ({ latitude_deg: 37, longitude_deg, definition: { kind: 'coordinate' } })
  const sample = { id: 'xy-test', name: '项目 XY', airport: { id: 'arp', icao: 'TEST', name: '算例', arp: position(81) },
    datasets: { obstacles: [], navaids: [], runways: [], fixes: ['a', 'b'].map((id, i) => ({ id, label: id.toUpperCase(), position: position(81 + i * 0.03) })) },
    charts: [{ id: 'c', name: '测试航图', points: ['a', 'b'].map(id => ({ id, position_ref: { kind: 'fix', id } })) }],
    procedures: [{ id: 'p', name: '测试程序', chart_id: 'c', kind: 'departure' }] }
  const errors = [], conversions = []
  page.on('pageerror', e => errors.push(e.message))
  page.on('request', r => { if (r.url().includes('/api/coordinates/')) conversions.push(r.url()) })
  try {
    await request.post(api + '/project/load', { data: sample })
    const scene = await (await request.get(api + '/map')).json()
    await page.goto('/')
    for (const name of ['坐标转换', '关键位置计算', '导航设施定位容差'])
      await expect(page.locator('.tool-catalog').getByRole('button', { name, exact: true })).toHaveCount(0)
    await expect(page.getByRole('columnheader', { name: /X \/ E/ })).toBeVisible()
    await expect(page.getByRole('columnheader', { name: /纬度|经度/ })).toHaveCount(0)
    await page.getByRole('radio', { name: '选择 A', exact: true }).check()
    await page.getByRole('main').getByRole('button', { name: '属性', exact: true }).click()
    const properties = page.getByRole('complementary', { name: '记录属性' })
    await expect(properties).toContainText(scene.fixes[0].xy[0].toFixed(2))
    await expect(properties.locator('details')).not.toHaveAttribute('open')
    await openProcedure(page, '测试程序')
    await page.getByRole('navigation', { name: '程序目录' }).getByRole('button', { name: '本图用点', exact: true }).click()
    const table = page.getByRole('region', { name: '本图用点表' })
    await expect(table.locator('.ag-row[row-index="0"] [col-id="x"]')).toHaveText(scene.fixes[0].xy[0].toFixed(2))
    await expect(table.locator('.ag-row[row-index="0"] [col-id="y"]')).toHaveText(scene.fixes[0].xy[1].toFixed(2))
    await openWind(page, '标称航迹')
    const form = page.getByRole('region', { name: '风螺旋工具', exact: true })
    for (const [index, label] of ['起点', '转弯点'].entries()) {
      await form.getByLabel(label, { exact: true }).selectOption(JSON.stringify({ kind: 'chart_point', chart_id: 'c', point_id: index ? 'b' : 'a' }))
      await expect(form.getByLabel(label + ' XY', { exact: true })).toContainText(scene.fixes[index].xy[0].toFixed(2))
    }
    for (const [label, value] of [['指示空速 IAS (kt)', '100'], ['计算高度 (m)', '1000'], ['ISA 温差 (°C)', '0'], ['坡度角 (°)', '25'], ['转角 (°)', '90']])
      await form.getByLabel(label, { exact: true }).fill(value)
    const response = page.waitForResponse(r => r.url().endsWith('/nominal-turns/preview'))
    await form.getByRole('button', { name: '预览', exact: true }).click()
    const result = await (await response).json()
    expect(result.result.geometry.inbound.start).toEqual(scene.fixes[0].xy)
    expect(result.result.geometry.inbound.end).toEqual(scene.fixes[1].xy)
    await page.screenshot({ path: info.outputPath('shared-project-xy.png') })
    expect(conversions).toEqual([])
    expect(errors).toEqual([])
  } finally { if (before) await request.post(api + '/project/load', { data: before }) }
})
