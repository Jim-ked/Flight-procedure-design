import { test, expect } from '@playwright/test'
import { api, openWind } from './workspace'

const canvas = page => page.locator('.map-canvas')
const resolution = async page => Number(await canvas(page).getAttribute('data-resolution'))
const nav = page => page.getByRole('navigation', { name: '工程目录' })
const tabs = page => page.getByRole('navigation', { name: '图面标签' })

async function clickMapCenter(page) {
  const box = await canvas(page).boundingBox()
  await page.mouse.click(box.x + box.width / 2, box.y + box.height / 2)
}

test('图表按记录联动，筛选不隐藏图层，缩放不重取几何', async ({ page, request }) => {
  const before = await (await request.get(`${api}/project`)).json()
  const calls = [], errors = []
  page.on('request', request => { if (request.url().includes('/api/')) calls.push([request.method(), new URL(request.url()).pathname]) })
  page.on('pageerror', error => errors.push(error.message))
  await page.goto('/')
  await expect(page.locator('.save-status')).toHaveText('已载入')
  await page.getByRole('searchbox', { name: '搜索定位点' }).fill('TN80')
  await page.getByRole('radio', { name: '选择 TN800', exact: true }).check()
  await page.getByRole('button', { name: '图面定位', exact: true }).click()
  await expect.poll(() => resolution(page)).toBeLessThan(10)
  const focused = await resolution(page)
  await page.getByRole('radio', { name: '选择 TN806', exact: true }).check()
  expect(await resolution(page)).toBe(focused)
  await clickMapCenter(page)
  await expect(page.getByRole('radio', { name: '选择 TN800', exact: true })).toBeChecked()
  await expect(page.getByRole('searchbox', { name: '搜索定位点' })).toHaveValue('TN80')
  await page.locator('.ol-zoom-in').click()
  await expect.poll(() => resolution(page)).toBeLessThan(focused)
  expect(await (await request.get(`${api}/project`)).json()).toEqual(before)
  expect(calls).toEqual([['GET', '/api/project'], ['GET', '/api/map']])
  expect(errors).toEqual([])
})

test('停靠窗格、表格最大化与分隔条不丢失工具草稿', async ({ page }, testInfo) => {
  await page.goto('/')
  await openWind(page, '标称航迹')
  const form = page.getByRole('region', { name: '标称局部转弯工具' })
  await form.getByLabel('指示空速 IAS (kt)').fill('205')
  const oldHeight = (await canvas(page).boundingBox()).height
  await page.locator('.map-table-panes > .splitpanes__splitter').press('ArrowDown')
  await expect.poll(async () => (await canvas(page).boundingBox()).height).toBeGreaterThan(oldHeight)
  await page.getByRole('button', { name: '最大化表格' }).click()
  await expect(canvas(page)).not.toBeVisible()
  await page.getByRole('button', { name: '还原表格' }).click()
  await expect(canvas(page)).toBeVisible()
  await page.getByRole('button', { name: '收起工具窗格' }).click()
  await expect(form).not.toBeVisible()
  await page.getByRole('button', { name: '工具窗格', exact: true }).click()
  await expect(form.getByLabel('指示空速 IAS (kt)')).toHaveValue('205')
  for (const [width, height] of [[1280,640],[1024,600],[1366,720]]) {
    await page.setViewportSize({ width, height })
    await expect(form.getByRole('button', { name: '生成', exact: true })).toBeInViewport()
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth && document.documentElement.scrollHeight <= innerHeight)).toBe(true)
    await page.screenshot({ path: testInfo.outputPath(`workspace-${width}x${height}.png`) })
  }
})

test('工程与程序独立保存图层和视域，程序用点能直接送入工具', async ({ page, request }) => {
  const before = await (await request.get(`${api}/project`)).json()
  const procedure = before.procedures[0]
  const errors = []
  page.on('pageerror', error => errors.push(error.message))
  try {
    await page.goto('/')
    await nav(page).getByRole('button', { name: procedure.name, exact: true }).click()
    await nav(page).getByRole('button', { name: '程序用点', exact: true }).first().click()
    await openWind(page, '标称航迹')
    const form = page.getByRole('region', { name: '标称局部转弯工具' })
    await form.getByRole('button', { name: '图面选取起点', exact: true }).click()
    await page.getByRole('region', { name: '程序用点表' }).getByRole('radio', { name: '选择 TN806', exact: true }).check()
    await expect(form.getByLabel('起点', { exact: true }).locator('option:checked')).toHaveText('TN806')
    await page.getByRole('button', { name: '图层', exact: true }).click()
    const fixes = page.getByRole('checkbox', { name: '定位点图层', exact: true })
    await expect(fixes).not.toBeChecked()
    await page.getByLabel('程序用点颜色').fill('#cc4400')
    const programResolution = await resolution(page)
    await tabs(page).getByRole('button', { name: '工程总览', exact: true }).click()
    await expect(fixes).toBeChecked()
    await fixes.uncheck()
    await tabs(page).getByRole('button', { name: procedure.name, exact: true }).click()
    await expect(page.getByLabel('程序用点颜色')).toHaveValue('#cc4400')
    await expect.poll(() => resolution(page)).toBeCloseTo(programResolution, 6)
    await page.getByRole('button', { name: '保存工程', exact: true }).click()
    await expect(page.locator('.save-status')).toHaveText('已保存 · 参数未应用')
    const saved = await (await request.get(`${api}/project`)).json()
    expect(saved.map_views.project.layers.fixes.visible).toBe(false)
    expect(saved.map_views[procedure.id].layers.procedure_points.color).toBe('#cc4400')
    expect(saved.datasets).toEqual(before.datasets)
    expect(saved.procedures).toEqual(before.procedures)
    page.once('dialog', dialog => dialog.accept())
    await page.reload()
    await nav(page).getByRole('button', { name: procedure.name, exact: true }).click()
    await page.getByRole('button', { name: '图层', exact: true }).click()
    await expect(page.getByLabel('程序用点颜色')).toHaveValue('#cc4400')
    expect(errors).toEqual([])
  } finally {
    await request.put(`${api}/project/map-views`, { data: before.map_views })
    await request.post(`${api}/project/save`, { data: {} })
  }
})
