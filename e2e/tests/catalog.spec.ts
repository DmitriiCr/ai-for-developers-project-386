import { expect, test } from '@playwright/test'

// Без подмены API и без page.route: страницы ходят в настоящий сервер.

test('гость с Главной переходит в пустой Каталог типов встреч', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByText('Дмитрий · запись на звонок')).toBeVisible()

  await page.getByRole('link', { name: 'Записаться' }).click()

  await expect(page).toHaveURL('/book')
  await expect(page.getByRole('heading', { level: 1, name: 'Каталог типов встреч' })).toBeVisible()
  await expect(page.getByText('Владелец пока не добавил типы встреч')).toBeVisible()
})
