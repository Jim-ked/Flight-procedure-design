import { test, expect } from '@playwright/test'
import { api, showContents } from './workspace'

test('工具按槽位从本图用点选取并保存引用', async ({ page, request }) => {
  const position = longitude_deg => ({ latitude_deg: 0, longitude_deg: 117 + longitude_deg, definition: { kind: 'coordinate' } })
  await request.post(api + '/project/load', { data: { id: 'tool-points', name: '工具引用算例',
    airport: { id: 'arp', icao: 'TEST', name: '算例', arp: position(0) },
    datasets: { fixes: [{ id: 'a', label: 'A', position: position(0) }, { id: 'b', label: 'B', position: position(0.02) }], navaids: [], runways: [], obstacles: [] },
    charts: [{ id: 'c', name: '本图' }], procedures: [{ id: 'p', name: '甲程序', chart_id: 'c', kind: 'departure' }] } })
  const adopted = await (await request.post(api + '/charts/c/points/adopt', { data: { position_refs: [{ kind: 'fix', id: 'a' }, { kind: 'fix', id: 'b' }] } })).json()
  const refs = adopted.map(row => ({ kind: 'chart_point', chart_id: 'c', point_id: row.point.id }))
  const errors = []; page.on('pageerror', e => errors.push(e.message))
  await page.goto('/'); await showContents(page, '程序'); await page.getByTitle('甲程序', { exact: true }).click()
  await page.getByRole('button', { name: '局部标称转弯', exact: true }).click()
  const tool = page.getByRole('region', { name: '风螺旋工具', exact: true })
  await tool.getByLabel('起点', { exact: true }).selectOption(JSON.stringify(refs[0]))
  await page.getByRole('navigation', { name: '程序目录' }).getByRole('button', { name: '本图用点', exact: true }).click()
  const table = page.getByRole('region', { name: '本图用点表' })
  await table.getByRole('checkbox').nth(2).check()
  await expect(tool.getByLabel('转弯点', { exact: true })).toHaveValue('')
  await table.getByRole('button', { name: '定位', exact: true }).click()
  await tool.getByRole('button', { name: '图面选取转弯点', exact: true }).click()
  const canvas = page.locator('.map-canvas')
  const box = await canvas.boundingBox()
  await canvas.click({ position: { x: box.width / 2, y: box.height / 2 } })
  await expect(tool.getByLabel('转弯点', { exact: true })).toHaveValue(JSON.stringify(refs[1]))
  for (const [label, value] of [['指示空速 IAS (kt)', '100'], ['计算高度 (m)', '1000'], ['ISA 温差 (°C)', '0'], ['坡度角 (°)', '25'], ['转角 (°)', '90']])
    await tool.getByLabel(label, { exact: true }).fill(value)
  await tool.getByRole('button', { name: '生成', exact: true }).click()
  await expect.poll(async () => (await (await request.get(api + '/project')).json()).nominal_turns.length).toBe(1)
  const saved = await (await request.get(api + '/project/file')).json()
  expect(saved.nominal_turns[0].inputs.start).toEqual(refs[0])
  expect(saved.nominal_turns[0].inputs.turn_point).toEqual(refs[1])
  expect(saved.datasets.fixes).toHaveLength(2)
  expect((await request.delete(api + '/charts/c/points/' + refs[1].point_id)).status()).toBe(409)
  expect(errors).toEqual([])
})
