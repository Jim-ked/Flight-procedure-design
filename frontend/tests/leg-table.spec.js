import { test, expect } from '@playwright/test'
import { api, showContents } from './workspace'

test('取点连续绘制，无需命名；共用、独用和修改仍保留身份', async ({ page, request }, testInfo) => {
  page.setDefaultTimeout(5000)
  const before = await (await request.get(api + '/project')).json()
  const location = await (await request.get(api + '/project/location')).json()
  const position = (lat, lon) => ({ latitude_deg: lat, longitude_deg: lon, definition: { kind: 'coordinate' } })
  const project = { id: 'draw-project', name: '绘图算例', airport: { id: 'airport', icao: 'TEST', name: '算例机场', arp: position(0, 0) },
    datasets: { fixes: [{ id: 'a', label: 'A', position: position(-0.0015, -0.005) }, { id: 'b', label: 'B', position: position(-0.0015, 0.005) }, { id: 'c', label: 'C', position: position(0.002, 0.005) }], navaids: [], obstacles: [], runways: [] },
    charts: [{ id: 'chart', name: '试验航图' }], procedures: [{ id: 'p', name: '甲程序', chart_id: 'chart', kind: 'departure' }, { id: 'q', name: '乙程序', chart_id: 'chart', kind: 'departure' }],
    map_views: { p: { layers: {}, camera: { center: [0, 0], resolution: 10 } }, q: { layers: {}, camera: { center: [0, 0], resolution: 10 } } } }
  await request.post(api + '/project/load', { data: project })
  const scene = await (await request.get(api + '/map')).json()
  const errors = []; page.on('pageerror', e => errors.push(e.message))
  const table = () => page.getByRole('region', { name: /^(航图|程序)航段表$/ })
  const form = () => page.getByRole('form', { name: '直线绘制' })
  const read = async () => (await request.get(api + '/project')).json()
  async function program(name) { await showContents(page, '程序'); await page.getByRole('navigation', { name: '程序目录' }).getByTitle(name, { exact: true }).click() }
  async function clickPoint(id) {
    const canvas = page.locator('.map-canvas')
    const box = await canvas.boundingBox()
    const resolution = Number(await canvas.getAttribute('data-resolution'))
    const xy = scene.fixes.find(p => p.id === id).xy
    await canvas.click({ position: { x: box.width / 2 + xy[0] / resolution, y: box.height / 2 - xy[1] / resolution } })
  }
  async function selectStart(label, right = false) { await table().getByRole('gridcell', { name: label, exact: true }).and(table().locator('[col-id="start"]')).first().click(right ? { button: 'right' } : {}) }
  try {
    await page.goto('/'); await program('甲程序')
    await table().getByRole('button', { name: '绘制直线', exact: true }).click()
    await expect(page.getByRole('dialog')).toHaveCount(0)
    await expect(page.getByRole('textbox', { name: '名称', exact: true })).toHaveCount(0)
    await clickPoint('a')
    await expect(form().getByLabel('起点', { exact: true })).toHaveValue(JSON.stringify({ kind: 'fix', id: 'a' }))
    await clickPoint('a')
    await expect(table().getByRole('alert')).toContainText('重合')
    expect((await read()).charts[0].legs).toEqual([])
    await clickPoint('b')
    await expect.poll(async () => (await read()).procedures[0].leg_uses.length).toBe(1)
    await expect(form().getByLabel('起点', { exact: true })).toHaveValue(JSON.stringify({ kind: 'fix', id: 'b' }))
    await clickPoint('c')
    await expect.poll(async () => (await read()).procedures[0].leg_uses.length).toBe(2)
    await page.keyboard.press('Escape')
    await expect(form()).toHaveCount(0)
    let state = await read()
    expect(state.charts[0].legs.map(l => l.name)).toEqual(['', ''])
    expect(state.charts[0].legs.map(l => [l.definition.start.id, l.definition.end.id])).toEqual([['a', 'b'], ['b', 'c']])
    const shared = state.charts[0].legs[0].id
    await program('乙程序')
    await table().getByRole('button', { name: '引用已有', exact: true }).click()
    const dialog = page.getByRole('dialog')
    await dialog.getByLabel('航段', { exact: true }).selectOption(shared)
    await dialog.getByRole('button', { name: '确定', exact: true }).click()
    await selectStart('A', true)
    await page.getByRole('menuitem', { name: '改为独用', exact: true }).click()
    await expect(page.getByRole('dialog')).toHaveCount(0)
    await expect.poll(async () => (await read()).charts[0].legs.length).toBe(3)
    state = await read()
    expect(state.procedures[1].leg_uses[0].leg_id).not.toBe(shared)
    await table().getByRole('button', { name: '编辑', exact: true }).click()
    await form().getByLabel('终点', { exact: true }).selectOption(JSON.stringify({ kind: 'fix', id: 'c' }))
    await form().getByRole('button', { name: '更新', exact: true }).click()
    await expect(form()).toHaveCount(0)
    state = await read()
    expect(state.charts[0].legs.find(l => l.id === shared).definition.end.id).toBe('b')
    expect(state.charts[0].legs[2].definition.end.id).toBe('c')
    await program('甲程序')
    await selectStart('B')
    await table().getByRole('button', { name: '上移', exact: true }).click()
    await expect(table().getByRole('button', { name: '上移', exact: true })).toBeDisabled()
    await page.setViewportSize({ width: 1024, height: 600 })
    await table().getByRole('button', { name: '绘制直线', exact: true }).click()
    await expect(form().getByRole('button', { name: '结束', exact: true })).toBeInViewport()
    await page.screenshot({ path: testInfo.outputPath('draw-1024.png') })
    await form().getByRole('button', { name: '结束', exact: true }).click()
    const snapshot = await (await request.get(api + '/project/file')).json()
    await request.post(api + '/project/load', { data: snapshot })
    await page.reload(); await program('乙程序')
    await selectStart('A')
    await table().getByRole('button', { name: '移除使用', exact: true }).click()
    await expect.poll(async () => (await read()).procedures[1].leg_uses.length).toBe(0)
    expect((await read()).charts[0].legs.length).toBe(3)
    expect(errors).toEqual([])
  } finally {
    await request.post(api + '/project/load', { data: before })
    if (location.path) await request.post(api + '/project/save', { data: { path: location.path } })
  }
})
