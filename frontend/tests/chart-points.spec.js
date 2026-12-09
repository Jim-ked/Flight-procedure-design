import { test, expect } from '@playwright/test'
import { api, showContents } from './workspace'

test('本图选入、表内编辑、批量属性和保存重开', async ({ page, request }, info) => {
  const position = { latitude_deg: 0, longitude_deg: 0, definition: { kind: 'coordinate' } }
  const project = { id: 'chart-test', name: '用点算例', airport: { id: 'arp', icao: 'TEST', name: '算例', arp: position },
    datasets: { obstacles: [], runways: [], fixes: [{ id: 'a', label: 'A', position }, { id: 'b', label: 'B', position: { ...position, longitude_deg: 0.01 } }],
      navaids: [{ id: 'a', ident: 'A', name: '同址台', facility_type: 'VOR', facility_group: 'VOR', position }] },
    charts: [{ id: 'c', name: '试验航图' }], procedures: [{ id: 'p', name: '甲程序', chart_id: 'c', kind: 'departure' }] }
  await request.post(api + '/project/load', { data: project })
  const errors = []; page.on('pageerror', e => errors.push(e.message))
  await page.goto('/')
  await showContents(page, '程序')
  await page.getByTitle('试验航图', { exact: true }).click()
  await page.getByRole('navigation', { name: '程序目录' }).getByRole('button', { name: '本图用点', exact: true }).click()
  const table = page.getByRole('region', { name: '本图用点表' })
  await table.getByRole('button', { name: '从项目选入' }).click()
  await table.getByRole('checkbox').first().check()
  await table.getByRole('button', { name: '加入本图' }).click()
  await expect(table.getByText('3 条', { exact: true })).toBeVisible()
  const role = table.locator('.ag-row[row-index="0"] [col-id="role"]')
  await role.dblclick()
  await role.locator('input').fill('IAF')
  await role.locator('input').press('Enter')
  await expect(role).toHaveText('IAF')
  await table.getByRole('checkbox').first().check()
  await table.getByLabel('批量字段').selectOption('reporting')
  await table.getByLabel('批量值').selectOption('compulsory')
  await table.getByRole('button', { name: '应用到所选' }).click()
  await expect(table.locator('[col-id="reporting"]').filter({ hasText: '强制报告' })).toHaveCount(3)
  await page.getByTitle('甲程序', { exact: true }).click()
  await page.getByRole('navigation', { name: '程序目录' }).getByRole('button', { name: '本图用点', exact: true }).click()
  await expect(table.getByText('3 条', { exact: true })).toBeVisible()
  const saved = await (await request.get(api + '/project/file')).json()
  expect(saved.charts[0].points).toHaveLength(3)
  expect(saved.charts[0].points[0].role).toBe('IAF')
  expect(saved.procedures[0].point_uses).toEqual([])
  await request.post(api + '/project/load', { data: saved })
  await page.reload(); await showContents(page, '程序')
  await page.getByTitle('试验航图', { exact: true }).click()
  await page.getByRole('navigation', { name: '程序目录' }).getByRole('button', { name: '本图用点', exact: true }).click()
  await expect(table.locator('[col-id="role"]').filter({ hasText: 'IAF' })).toHaveCount(1)
  await page.setViewportSize({ width: 1024, height: 600 })
  await page.screenshot({ path: info.outputPath('chart-points-1024.png') })
  expect(errors).toEqual([])
})
