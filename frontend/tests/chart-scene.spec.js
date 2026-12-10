import { test, expect } from '@playwright/test'

test('航图明确设置坐标、引用图层独立显隐及打开对应表', async ({ page, request }) => {
  const errors = []
  page.on('pageerror', e => errors.push(e.message))
  await request.post('/api/project/new', { data: { name: '投影检查', airport_name: '测试', icao: 'TEST', latitude_deg: 37, longitude_deg: 80, geographic_datum: 'WGS84' } })
  const fields = await (await request.get('/api/project/tables/schema/obstacles')).json()
  const tables = []
  for (const name of ['内圈障碍物', '外圈障碍物', '未引用障碍物']) {
    const values = { external_id: '1', name: '塔', longitude_deg: 80, latitude_deg: 37, top_elevation_m: 1500 }
    const content = fields.map(f => f.name).join(',') + '\n' + fields.map(f => values[f.name] ?? '').join(',') + '\n'
    const response = await request.post('/api/project/tables/import', { data: { category: 'obstacles', name, datum: 'WGS84', fields, content } })
    expect(response.status(), await response.text()).toBe(201)
    tables.push(await response.json())
  }
  const chart = await (await request.post('/api/charts', { data: { name: '坐标航图' } })).json()
  for (const table of tables.slice(0, 2)) expect((await request.post(`/api/charts/${chart.id}/data`, { data: { table_id: table.id } })).ok()).toBeTruthy()
  await page.goto('/')
  await page.getByRole('navigation', { name: '内容分类' }).getByRole('button', { name: '程序', exact: true }).click()
  await page.getByRole('button', { name: '坐标航图', exact: true }).click()
  await page.getByRole('button', { name: '设置航图坐标', exact: true }).click()
  const panel = page.getByRole('region', { name: '航图坐标设置' })
  await panel.getByLabel('查找投影').fill('32644')
  await panel.getByLabel('投影坐标系', { exact: true }).selectOption('32644')
  await panel.getByRole('button', { name: '应用到本图' }).click()
  await expect(page.locator('.map-footer')).toContainText('EPSG:32644')
  await page.getByRole('button', { name: '收起工具窗格' }).click()
  await page.getByRole('navigation', { name: '内容分类' }).getByRole('button', { name: '图层', exact: true }).click()
  const layers = page.getByRole('region', { name: '图层目录' })
  await expect(layers.getByLabel('内圈障碍物图层')).toBeChecked()
  await expect(layers.getByLabel('外圈障碍物图层')).toBeChecked()
  await expect(layers.getByLabel('未引用障碍物图层')).toHaveCount(0)
  await layers.getByLabel('外圈障碍物图层').uncheck()
  await expect(layers.getByLabel('内圈障碍物图层')).toBeChecked()
  await layers.getByRole('button', { name: '外圈障碍物', exact: true }).click()
  await layers.getByRole('button', { name: '属性表', exact: true }).click()
  const view = page.getByRole('region', { name: '航图数据引用' })
  await expect(view.getByLabel('本图数据表')).toHaveValue(tables[1].id)
  await expect(view.locator('.ag-row [col-id="__x"]')).toHaveText('411022.676')
  await view.getByRole('button', { name: '移除引用', exact: true }).click()
  await expect(layers.getByLabel('外圈障碍物图层')).toHaveCount(0)
  expect((await (await request.get('/api/project')).json()).tables).toHaveLength(3)
  expect(errors).toEqual([])
})
