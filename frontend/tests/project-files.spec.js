import { test, expect } from '@playwright/test'
import { api, openWind, showContents } from './workspace'

test('项目新建、文件读写、另存为、取消与跨项目状态清理', async ({ page, request }, testInfo) => {
  page.setDefaultTimeout(5000)
  // 只替换系统选择窗口；句柄、读写流和 IndexedDB 使用浏览器真实实现。
  await page.addInitScript(() => {
    window.fileTest = { open: null, save: null, saves: 0, failWrite: false }
    window.showOpenFilePicker = async () => {
      if (!window.fileTest.open) throw new DOMException('取消', 'AbortError')
      return [await (await navigator.storage.getDirectory()).getFileHandle(window.fileTest.open)]
    }
    window.showSaveFilePicker = async () => {
      window.fileTest.saves++
      if (!window.fileTest.save) throw new DOMException('取消', 'AbortError')
      return (await navigator.storage.getDirectory()).getFileHandle(window.fileTest.save, { create: true })
    }
    const create = FileSystemFileHandle.prototype.createWritable
    FileSystemFileHandle.prototype.createWritable = async function (...args) {
      const writer = await create.apply(this, args)
      if (!window.fileTest.failWrite) return writer
      return { write: async () => { throw new Error('写入检查失败') }, close: () => writer.close(), abort: () => writer.abort() }
    }
  })
  const errors = []
  page.on('pageerror', error => errors.push(error.message))
  async function fileAction(name) {
    await page.locator('.project-file-menu summary').click()
    await page.getByRole('menu', { name: '项目文件' }).getByRole('menuitem', { name, exact: true }).click()
  }
  async function diskFile(name) {
    return page.evaluate(async name => JSON.parse(await (await (await navigator.storage.getDirectory()).getFileHandle(name)).getFile().then(file => file.text())), name)
  }
  async function writeDiskFile(name, data) {
    await page.evaluate(async ({ name, data }) => {
      const handle = await (await navigator.storage.getDirectory()).getFileHandle(name, { create: true })
      const writer = await handle.createWritable(); await writer.write(data); await writer.close()
    }, { name, data: typeof data === 'string' ? data : JSON.stringify(data) })
  }
  async function renameProject(name) {
    await showContents(page, '数据')
    await page.getByRole('button', { name: '项目操作', exact: true }).click()
    await page.getByRole('menuitem', { name: /^重命名/ }).click()
    const dialog = page.getByRole('dialog', { name: '重命名项目' })
    await dialog.getByLabel('名称', { exact: true }).fill(name)
    await dialog.getByRole('button', { name: '确定', exact: true }).click()
    await expect(dialog).toHaveCount(0)
  }
  const initial = await (await request.get(api + '/project')).json()
  await page.goto('/')
  if (!initial) await expect(page.getByRole('heading', { name: '尚未打开项目' })).toBeVisible()
  await fileAction('新建项目…')
  const form = page.getByRole('dialog', { name: '新建项目', exact: true })
  await expect(form.getByLabel('ARP 纬度 (°)', { exact: true })).toHaveValue('')
  await form.getByLabel('项目名称', { exact: true }).fill('甲项目')
  await form.getByLabel('机场名称', { exact: true }).fill('甲机场')
  await form.getByLabel('ICAO', { exact: true }).fill('TEST')
  await form.getByLabel('ARP 纬度 (°)', { exact: true }).fill('37.123456789')
  await form.getByLabel('ARP 经度 (°)', { exact: true }).fill('79.987654321')
  await page.setViewportSize({ width: 1024, height: 600 })
  await expect(form.getByRole('button', { name: '创建', exact: true })).toBeInViewport()
  await page.screenshot({ path: testInfo.outputPath('new-project-1024.png') })
  const needsConfirmation = (await page.getByRole('status').first().innerText()).includes('未保存')
  await form.getByRole('button', { name: '创建', exact: true }).click()
  const confirmation = page.getByRole('dialog', { name: '切换项目', exact: true })
  if (needsConfirmation) await confirmation.getByRole('button', { name: '不保存，继续', exact: true }).click()
  await expect(page.locator('.project-title')).toHaveText('— 甲项目')
  const created = await (await request.get(api + '/project')).json()
  expect(created.airport.arp.latitude_deg).toBe(37.123456789)
  expect(Object.values(created.datasets).every(rows => rows.length === 0)).toBe(true)
  await page.getByRole('button', { name: '保存工程', exact: true }).click()
  await expect(page.getByRole('status').first()).toHaveText('未保存')
  await page.evaluate(() => { window.fileTest.save = 'alpha.fpd.json' })
  await page.keyboard.press('Control+s')
  await expect(page.getByRole('status').first()).toHaveText('已保存')
  expect((await diskFile('alpha.fpd.json')).airport.arp).toEqual(created.airport.arp)
  await page.reload()
  await expect(page.locator('.project-title')).toHaveText('— 甲项目')
  await renameProject('甲项目已更名')
  await page.keyboard.press('Control+s')
  await expect(page.getByRole('status').first()).toHaveText('已保存')
  expect(await page.evaluate(() => window.fileTest.saves)).toBe(0)
  expect((await diskFile('alpha.fpd.json')).name).toBe('甲项目已更名')
  await renameProject('副本项目名称')
  await page.evaluate(() => { window.fileTest.save = 'copy.fpd.json' })
  await fileAction('另存为…')
  await expect(page.getByRole('status').first()).toHaveText('已保存')
  expect((await diskFile('copy.fpd.json')).name).toBe('副本项目名称')
  expect((await diskFile('alpha.fpd.json')).name).toBe('甲项目已更名')
  await renameProject('写入后名称')
  await page.evaluate(() => { window.fileTest.failWrite = true })
  await page.keyboard.press('Control+s')
  await expect(page.getByRole('alert')).toContainText('写入检查失败')
  await expect(page.getByRole('status').first()).toHaveText('未保存')
  expect((await diskFile('copy.fpd.json')).name).toBe('副本项目名称')
  await page.evaluate(() => { window.fileTest.failWrite = false })
  await page.keyboard.press('Control+s')
  await expect(page.getByRole('status').first()).toHaveText('已保存')
  await writeDiskFile('bad.json', { name: '非项目文件' })
  await page.evaluate(() => { window.fileTest.open = 'bad.json' })
  await fileAction('打开项目…')
  await expect(page.getByRole('alert')).toContainText('422')
  expect((await (await request.get(api + '/project')).json()).name).toBe('写入后名称')
  const second = { ...created, name: '乙项目', airport: { ...created.airport, name: '乙机场', icao: 'DEMO',
    arp: { ...created.airport.arp, latitude_deg: 20, longitude_deg: 110 } } }
  await writeDiskFile('beta.fpd.json', second)
  await openWind(page, '风螺旋')
  await page.getByRole('region', { name: '风螺旋工具', exact: true }).getByRole('textbox', { name: '名称', exact: true }).fill('未应用草稿')
  await page.evaluate(() => { window.fileTest.open = 'beta.fpd.json' })
  await fileAction('打开项目…')
  await expect(confirmation.getByRole('button', { name: '保存并继续', exact: true })).toBeDisabled()
  await confirmation.getByRole('button', { name: '取消', exact: true }).click()
  await expect(page.getByRole('region', { name: '风螺旋工具', exact: true }).getByRole('textbox', { name: '名称', exact: true })).toHaveValue('未应用草稿')
  await fileAction('打开项目…')
  await confirmation.getByRole('button', { name: '不保存，继续', exact: true }).click()
  await expect(page.locator('.project-title')).toHaveText('— 乙项目')
  await expect(page.getByRole('status').first()).toHaveText('已载入')
  await openWind(page, '风螺旋')
  await expect(page.getByRole('region', { name: '风螺旋工具', exact: true }).getByRole('textbox', { name: '名称', exact: true })).not.toHaveValue('未应用草稿')
  expect((await (await request.get(api + '/project')).json()).airport.arp.longitude_deg).toBe(110)
  await renameProject('乙项目已保存')
  await page.evaluate(() => { window.fileTest.open = 'alpha.fpd.json' })
  await fileAction('打开项目…')
  await confirmation.getByRole('button', { name: '保存并继续', exact: true }).click()
  await expect(page.locator('.project-title')).toHaveText('— 甲项目已更名')
  expect((await diskFile('beta.fpd.json')).name).toBe('乙项目已保存')
  expect((await (await request.get(api + '/project')).json()).airport.arp.longitude_deg).toBe(79.987654321)
  expect(errors).toEqual([])
})
