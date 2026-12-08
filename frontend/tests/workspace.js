export const api = (process.env.FPD_API_TARGET || 'http://127.0.0.1:8000') + '/api'

export function pointCheckbox(page, name) {
  return page.getByRole('region', { name: '程序用点表' }).getByRole('row').filter({ has: page.getByRole('gridcell', { name, exact: true }) }).getByRole('checkbox')
}

export async function showContents(page, name) {
  await page.getByRole('navigation', { name: '内容分类' }).getByRole('button', { name, exact: true }).click()
}
export async function openData(page, name) {
  await showContents(page, '数据')
  await page.getByRole('navigation', { name: '数据目录' }).getByRole('button', { name: new RegExp(name) }).click()
}
export async function openProcedure(page, name) {
  await showContents(page, '程序')
  await page.getByRole('navigation', { name: '程序目录' }).getByRole('button', { name, exact: true }).click()
}
export async function openWind(page, action) {
  if (!await page.getByRole('button', { name: '返回工具目录' }).isVisible()) {
    await page.locator('.tool-catalog').getByRole('button', { name: '风螺旋', exact: true }).click()
  }
  if (action === '转弯参数') {
    const units = page.locator('.unit-settings')
    if (await units.getAttribute('open') === null) await units.locator('summary').click()
  } else {
    await page.getByLabel('绘制内容').selectOption(action === '标称航迹' ? 'nominal' : 'spiral')
  }
}
