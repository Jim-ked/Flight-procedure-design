import { test, expect } from '@playwright/test'
import { api, openData } from './workspace'

const projectUrl = `${api}/project`

test('四类数据浏览保留筛选，窗口内独立滚动且不修改数据', async ({ page, request }, testInfo) => {
  const before = await (await request.get(projectUrl)).json()
  const scene = await (await request.get(api + '/map')).json()
  const mutations = []
  const browserErrors = []
  page.on('request', request => { if (request.method() !== 'GET') mutations.push(request.url()) })
  page.on('pageerror', error => browserErrors.push(error.message))
  await page.goto('/')
  await expect(page.getByRole('searchbox', { name: '搜索定位点' })).toBeVisible()
  await expect(page.getByRole('columnheader', { name: '定位依据' })).toHaveCount(0)
  await page.getByRole('searchbox', { name: '搜索定位点' }).fill('TN80')
  await page.getByRole('radio', { name: '选择 TN800', exact: true }).check()
  await page.getByRole('main').getByRole('button', { name: '属性', exact: true }).click()
  const xy = scene.fixes.find(row => row.label === 'TN800').xy
  await expect(page.getByRole('complementary', { name: '记录属性' })).toContainText(xy[0].toFixed(2))
  await expect(page.getByRole('columnheader', { name: /X \/ E/ })).toBeVisible()
  await expect(page.getByRole('columnheader', { name: /纬度|经度/ })).toHaveCount(0)
  for (const name of ['障碍物', '跑道', '导航台']) {
    await openData(page, name)
    await expect(page.getByRole('searchbox', { name: `搜索${name}` })).toBeVisible()
    await page.getByRole('main').getByRole('button', { name: '属性', exact: true }).click()
    await page.getByRole('radio').first().check()
    await expect(page.getByRole('complementary', { name: '记录属性' })).toContainText('X / E (m)')
    await expect(page.getByRole('complementary', { name: '记录属性' })).not.toContainText(/来源|定位依据|原始纬度|原始经度|第 .* 页/)
  }
  await openData(page, '定位点')
  await expect(page.getByRole('searchbox', { name: '搜索定位点' })).toHaveValue('TN80')
  await expect(page.getByRole('radio', { name: '选择 TN800', exact: true })).toBeChecked()
  await page.getByRole('searchbox', { name: '搜索定位点' }).fill('')
  await page.screenshot({ path: testInfo.outputPath('data-1280x640.png') })
  await page.setViewportSize({ width: 1024, height: 600 })
  await page.screenshot({ path: testInfo.outputPath('data-1024x600.png') })
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
  expect(await page.evaluate(() => document.documentElement.scrollHeight <= innerHeight)).toBe(true)
  await expect(page.getByRole('button', { name: '保存工程' })).toBeInViewport()
  const after = await (await request.get(projectUrl)).json()
  expect(after.datasets).toEqual(before.datasets)
  expect(mutations).toEqual([])
  expect(browserErrors).toEqual([])
})
