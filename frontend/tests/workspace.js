export const api = (process.env.FPD_API_TARGET || 'http://127.0.0.1:8000') + '/api'

export async function openData(page, name) {
  const group = page.locator('.project-datasets')
  if (await group.getAttribute('open') === null) await group.locator('summary').click()
  await group.getByRole('button', { name: new RegExp(name) }).click()
}

export async function openWind(page, action) {
  if (await page.getByRole('button', { name: '返回工具目录' }).isVisible()) {
    await page.locator('.action-tabs').getByRole('button', { name: action, exact: true }).click()
  } else {
    await page.locator('.tool-catalog').getByRole('button', { name: '风螺旋', exact: true }).click()
    await page.locator('.action-tabs').getByRole('button', { name: action, exact: true }).click()
  }
}
