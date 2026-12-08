import { test, expect } from '@playwright/test'
import { api, openProcedure, pointCheckbox } from './workspace'

test('构造出口加入路径、随源更新、保存重开并解除引用', async ({ page, request }, testInfo) => {
  page.setDefaultTimeout(5000)
  const before = await (await request.get(`${api}/project`)).json()
  const owner = before.procedures[0]
  const path = owner.paths.find(item => item.id === 'via_TN806')
  const ownerUrl = `${api}/procedures/${encodeURIComponent(owner.id)}`
  const pathUrl = `${ownerUrl}/paths/${encodeURIComponent(path.id)}`
  const inputs = { name: '出口引用检查', start: { kind: 'fix', id: 'TN806' },
    turn_point: { kind: 'fix', id: 'TN804' }, ias_kt: 205, altitude_m: 2700,
    isa_deviation_c: 15, bank_deg: 25, turn_direction: 'left', end: { kind: 'turn_angle', angle_deg: 90 } }
  const createdResponse = await request.post(`${api}/nominal-turns?procedure_id=${encodeURIComponent(owner.id)}`, { data: inputs })
  expect(createdResponse.ok()).toBe(true)
  const created = (await createdResponse.json()).object
  const sourceUrl = `${api}/nominal-turns/${created.id}`
  const reference = { kind: 'result', object_id: created.id, part_key: 'turn_exit' }
  const errors = []
  page.on('pageerror', error => errors.push(error.message))
  try {
    await page.goto('/')
    await openProcedure(page, '经 TN806')
    await page.getByRole('button', { name: '添加路径项' }).click()
    const dialog = page.getByRole('dialog')
    await dialog.getByLabel('选点范围').selectOption('results')
    await dialog.getByRole('radio', { name: '出口引用检查 · 转弯出口', exact: true }).check()
    await page.setViewportSize({ width: 1024, height: 600 })
    await expect(dialog.getByRole('button', { name: '添加', exact: true })).toBeInViewport()
    await page.screenshot({ path: testInfo.outputPath('add-result-1024x600.png') })
    const addedResponse = page.waitForResponse(response => response.url().endsWith('/occurrences') && response.request().method() === 'POST')
    await dialog.getByRole('button', { name: '添加', exact: true }).click()
    const added = await (await addedResponse).json()
    const use = added.point_uses.find(item => item.position_ref.kind === 'result' && item.position_ref.object_id === created.id)
    expect(use.position_ref).toEqual(reference)
    const firstXY = added.map_points.find(item => item.id === use.id).xy
    await page.getByRole('button', { name: '查看用点', exact: true }).click()
    const table = page.getByRole('region', { name: '程序用点表' })
    await table.getByRole('button', { name: '属性', exact: true }).click()
    const properties = page.getByRole('region', { name: '程序用点属性' })
    await expect(properties.getByRole('button', { name: '删除用点', exact: true })).toBeDisabled()
    await expect(properties.getByRole('button', { name: '编辑构造', exact: true })).toBeVisible()
    await properties.getByLabel('注记', { exact: true }).fill('待应用草稿')
    await properties.getByRole('button', { name: '编辑构造', exact: true }).click()
    const form = page.getByRole('region', { name: '风螺旋工具', exact: true })
    await form.getByRole('textbox', { name: '名称', exact: true }).fill('出口引用已更新')
    await form.getByLabel('转角 (°)', { exact: true }).fill('120')
    const updatedResponse = page.waitForResponse(response => response.url().endsWith(`/api/nominal-turns/${created.id}`) && response.request().method() === 'PUT')
    await form.getByRole('button', { name: '更新', exact: true }).click()
    const updated = await (await updatedResponse).json()
    expect(updated.procedure_points[owner.id].find(item => item.id === use.id).xy).not.toEqual(firstXY)
    const label = '出口引用已更新 · 转弯出口'
    await expect(table.getByRole('gridcell', { name: label, exact: true })).toBeVisible()
    await pointCheckbox(page, label).check()
    await table.getByRole('button', { name: '属性', exact: true }).click()
    await expect(properties.getByLabel('注记', { exact: true })).toHaveValue('待应用草稿')
    await properties.getByRole('button', { name: '还原', exact: true }).click()
    await table.getByRole('button', { name: '定位', exact: true }).click()
    await page.screenshot({ path: testInfo.outputPath('result-use-1024x600.png') })
    await page.getByRole('button', { name: '保存工程', exact: true }).click()
    await expect(page.getByRole('status').first()).toHaveText('已保存')
    await page.reload()
    await openProcedure(page, '程序用点')
    await pointCheckbox(page, label).check()
    await table.getByRole('button', { name: '属性', exact: true }).click()
    await properties.getByRole('button', { name: '编辑构造', exact: true }).click()
    await form.getByRole('button', { name: '删除', exact: true }).click()
    await expect(form.getByRole('alert')).toContainText('409')
    await openProcedure(page, '经 TN806')
    await page.getByRole('radio', { name: `选择 ${label}`, exact: true }).check()
    await page.getByRole('button', { name: '移除引用', exact: true }).click()
    await openProcedure(page, '程序用点')
    await pointCheckbox(page, label).check()
    await table.getByRole('button', { name: '属性', exact: true }).click()
    await expect(properties).toContainText('未用于路径')
    await properties.getByRole('button', { name: '删除用点', exact: true }).click()
    await expect(table.getByRole('gridcell', { name: label, exact: true })).toHaveCount(0)
    await openProcedure(page, '出口引用已更新')
    await form.getByRole('button', { name: '删除', exact: true }).click()
    await expect(page.getByRole('navigation', { name: '程序目录' }).getByRole('button', { name: '出口引用已更新', exact: true })).toHaveCount(0)
    const after = await (await request.get(`${api}/project`)).json()
    expect(after.datasets).toEqual(before.datasets)
    expect(after.procedures).toEqual(before.procedures)
    expect(after.nominal_turns).toEqual(before.nominal_turns)
    expect(errors).toEqual([])
  } finally {
    const current = await (await request.get(`${api}/project`)).json()
    for (const procedure of current.procedures) {
      const base = `${api}/procedures/${encodeURIComponent(procedure.id)}`
      for (const use of procedure.point_uses.filter(item => item.position_ref.kind === 'result' && item.position_ref.object_id === created.id)) {
        for (const route of procedure.paths) {
          for (const occurrence of route.occurrences.filter(item => item.anchor.point_use_id === use.id)) {
            await request.delete(`${base}/paths/${encodeURIComponent(route.id)}/occurrences/${occurrence.id}`)
          }
        }
        await request.delete(`${base}/point-uses/${use.id}`)
      }
    }
    if (current.nominal_turns.some(item => item.id === created.id)) await request.delete(sourceUrl)
    await request.put(`${api}/project/map-views`, { data: before.map_views })
    await request.post(`${api}/project/save`, { data: {} })
  }
})
