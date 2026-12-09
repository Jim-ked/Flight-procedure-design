import { test, expect } from '@playwright/test'
import { api, showContents } from './workspace'

test('程序点序重复经过、排序和移除，保留本图唯一用点', async ({ page, request }, info) => {
  const position = { latitude_deg: 0, longitude_deg: 117, definition: { kind: 'coordinate' } }
  await request.post(api + '/project/load', { data: { id: 'sequence', name: '点序算例', airport: { id: 'arp', icao: 'TEST', name: '算例', arp: position },
    datasets: { fixes: [{ id: 'a', label: 'A', position }, { id: 'b', label: 'B', position: { ...position, longitude_deg: 117.01 } }], obstacles: [], navaids: [], runways: [] },
    charts: [{ id: 'c', name: '试验航图' }], procedures: [{ id: 'p', chart_id: 'c', name: '甲程序', kind: 'departure' }, { id: 'q', chart_id: 'c', name: '乙程序', kind: 'departure' }] } })
  const points = await (await request.post(api + '/charts/c/points/adopt', { data: { position_refs: [{ kind: 'fix', id: 'a' }, { kind: 'fix', id: 'b' }] } })).json()
  const errors = []; page.on('pageerror', e => errors.push(e.message))
  await page.goto('/'); await showContents(page, '程序'); await page.getByTitle('甲程序', { exact: true }).click()
  await page.getByRole('navigation', { name: '程序目录' }).getByRole('button', { name: '点序', exact: true }).click()
  const table = page.getByRole('region', { name: '程序点序表' })
  for (const index of [0, 1, 0]) {
    await table.getByLabel('本图用点', { exact: true }).selectOption(points[index].point.id)
    await table.getByRole('button', { name: '追加经过' }).click()
  }
  await expect(table.getByText('3 次经过')).toBeVisible()
  await table.getByRole('button', { name: '上移第 2 项' }).click()
  await expect(table.locator('tbody tr').first()).toContainText('B')
  await page.getByRole('navigation', { name: '程序目录' }).getByRole('button', { name: '本图用点', exact: true }).click()
  const chartTable = page.getByRole('region', { name: '本图用点表' })
  await chartTable.getByRole('checkbox').nth(1).check()
  await chartTable.getByRole('button', { name: '移除用点' }).click()
  await expect(chartTable.getByRole('alert')).toContainText('甲程序')
  await page.getByRole('navigation', { name: '程序目录' }).getByRole('button', { name: '点序', exact: true }).click()
  await table.getByRole('button', { name: '移除第 2 次经过' }).click()
  await expect(table.getByText('2 次经过')).toBeVisible()
  await page.getByTitle('乙程序', { exact: true }).click()
  await page.getByRole('navigation', { name: '程序目录' }).getByRole('button', { name: '点序', exact: true }).click()
  await expect(table.getByText('0 次经过')).toBeVisible()
  await page.getByTitle('甲程序', { exact: true }).click()
  await page.getByRole('navigation', { name: '程序目录' }).getByRole('button', { name: '点序', exact: true }).click()
  await expect(table.getByText('2 次经过')).toBeVisible()
  const saved = await (await request.get(api + '/project/file')).json()
  expect(saved.charts[0].points).toHaveLength(2)
  expect(saved.charts[0].legs).toEqual([])
  expect(saved.procedures[0].point_sequence.map(x => x.chart_point_id)).toEqual([points[1].point.id, points[0].point.id])
  await request.post(api + '/project/load', { data: saved }); await page.reload(); await showContents(page, '程序')
  await page.getByTitle('甲程序', { exact: true }).click()
  await page.getByRole('navigation', { name: '程序目录' }).getByRole('button', { name: '点序', exact: true }).click()
  await expect(table.getByText('2 次经过')).toBeVisible()
  await page.setViewportSize({ width: 1024, height: 600 })
  await page.screenshot({ path: info.outputPath('sequence-1024.png') })
  expect(errors).toEqual([])
})
