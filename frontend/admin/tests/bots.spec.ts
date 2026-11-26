import { expect, test } from '@playwright/test'
import type { Page } from '@playwright/test'

const storedBot = {
  id: 9023146011,
  telegram_id: 123456701,
  name: 'Papilio Media',
  username: 'papilio_media_bot',
  connected: true,
  checked_at: '2026-11-26T09:14:00+00:00',
}

async function signIn(page: Page) {
  await page.addInitScript(() => localStorage.setItem('papilio-downloader.admin.locale', 'en'))
  await page.route('**/api/admin/auth/tokens', (route) =>
    route.fulfill({ json: { success: true, data: { access_token: 'test-access', refresh_token: 'test-refresh' } } }))
  await page.route('**/api/admin/account/me', (route) =>
    route.fulfill({ json: { success: true, data: { first_name: 'Test', last_name: 'Operator', mobile: '09121234567' } } }))
  await page.goto('/')
  await page.getByLabel('Mobile number').fill('09121234567')
  await page.getByLabel('Password', { exact: true }).fill('sample-password')
  await page.getByRole('button', { name: 'Sign in to panel' }).click()
}

test('keeps the close control square and returns focus to the register button', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await page.route('**/api/admin/telegram/bots?*', (route) =>
    route.fulfill({ json: {
      success: true, data: [],
      meta: { total_items: 0, total_pages: 0, has_prev: false, has_next: false },
    } }))
  await signIn(page)
  const register = page.getByRole('button', { name: 'Register first bot' })
  await register.click()
  const dialog = page.getByRole('dialog', { name: 'Register a bot' })
  const close = dialog.getByRole('button', { name: 'Close' })
  const { width, height } = await close.evaluate(button => ({
    width: button.getBoundingClientRect().width,
    height: button.getBoundingClientRect().height,
  }))
  expect(width).toBeCloseTo(height, 1)
  await expect(dialog.getByLabel('Bot token')).not.toHaveAttribute('placeholder', /.+/)
  await close.click()
  await expect(dialog).toBeHidden()
  await expect(register).toBeFocused()
})

test('registers the first bot only after the API confirms it', async ({ page }) => {
  let registered = false
  let submissions = 0
  await page.route(/\/api\/admin\/telegram\/bots(?:\?.*)?$/, async (route) => {
    expect(route.request().headers().authorization).toBe('Bearer test-access')
    if (route.request().method() === 'GET') {
      await route.fulfill({ json: {
        success: true,
        data: registered ? [storedBot] : [],
        meta: { total_items: Number(registered), total_pages: Number(registered), has_prev: false, has_next: false },
      } })
      return
    }
    submissions++
    if (submissions === 1) {
      expect(route.request().postDataJSON()).toEqual({ token: '123456701:invalid' })
      await route.fulfill({ status: 422, json: { success: false, error: { message_code: 'telegram_bot_rejected', message: 'Not authorized' } } })
      return
    }
    expect(route.request().postDataJSON()).toEqual({ token: '123456701:test-token' })
    registered = true
    await route.fulfill({ json: { success: true, data: storedBot } })
  })

  await signIn(page)
  await page.getByRole('button', { name: 'Register first bot' }).click()
  const dialog = page.getByRole('dialog', { name: 'Register a bot' })
  const token = dialog.getByLabel('Bot token', { exact: true })
  await expect(token).toBeFocused()
  await expect(token).toHaveAttribute('type', 'password')
  await token.fill('invalid-format')
  await dialog.getByRole('button', { name: 'Register bot' }).click()
  await expect(token).toHaveAttribute('aria-invalid', 'true')
  expect(submissions).toBe(0)
  await token.fill('123456701:invalid')
  await dialog.getByRole('button', { name: 'Register bot' }).click()
  await expect(dialog.getByRole('alert')).toHaveText('Telegram rejected this bot token.')
  await expect(token).toHaveValue('123456701:invalid')
  await token.fill('123456701:test-token')
  await dialog.getByRole('button', { name: 'Register bot' }).click()
  await expect(dialog).toBeHidden()
  const bot = page.getByRole('row', { name: /Papilio Media/ })
  await expect(bot.getByText('@papilio_media_bot')).toBeVisible()
  await expect(bot.getByText('Connected', { exact: true })).toBeVisible()
  await expect(page.getByRole('status')).toContainText('Papilio Media')
  expect(await page.evaluate(() => JSON.stringify([localStorage, sessionStorage]))).not.toContain('test-token')
})

test('uses server pagination and nullable status without treating missing permission as an empty list', async ({ page }) => {
  await page.route('**/api/admin/telegram/bots?*', async (route) => {
    const params = new URL(route.request().url()).searchParams
    expect(params.get('per_page')).toBe('20')
    if (params.get('page') === '2') {
      await route.fulfill({ status: 403, json: { success: false } })
    } else {
      await route.fulfill({ json: {
        success: true,
        data: [{ ...storedBot, connected: null }],
        meta: { total_items: 21, total_pages: 2, has_prev: false, has_next: true },
      } })
    }
  })
  await signIn(page)
  await expect(page.getByRole('row', { name: /Papilio Media/ }).getByText('Unknown')).toBeVisible()
  await page.getByRole('button', { name: 'Next page' }).click()
  await expect(page.getByRole('alert')).toHaveText('This account does not have access to Telegram bots.')
  await expect(page.getByRole('button', { name: 'Register first bot' })).toHaveCount(0)
})

test('refreshes the inventory without resubmitting an unconfirmed registration', async ({ page }) => {
  let registered = false
  let submissions = 0
  await page.route(/\/api\/admin\/telegram\/bots(?:\?.*)?$/, async (route) => {
    if (route.request().method() === 'POST') {
      submissions++
      registered = true
      await route.abort('failed')
      return
    }
    await route.fulfill({ json: {
      success: true,
      data: registered ? [storedBot] : [],
      meta: { total_items: Number(registered), total_pages: Number(registered), has_prev: false, has_next: false },
    } })
  })
  await signIn(page)
  await page.getByRole('button', { name: 'Register first bot' }).click()
  const dialog = page.getByRole('dialog', { name: 'Register a bot' })
  await dialog.getByLabel('Bot token').fill('123456701:test-token')
  await dialog.getByRole('button', { name: 'Register bot' }).click()
  await expect(dialog.getByRole('alert')).toContainText('Registration could not be confirmed.')
  await expect(dialog.getByRole('button', { name: 'Register bot' })).toHaveCount(0)
  await dialog.getByRole('button', { name: 'Refresh list' }).click()
  await expect(page.getByRole('row', { name: /Papilio Media/ })).toBeVisible()
  await expect(dialog).toBeHidden()
  expect(submissions).toBe(1)
})

test('returns to sign-in if the protected inventory rejects the session', async ({ page }) => {
  await page.route('**/api/admin/telegram/bots?*', (route) =>
    route.fulfill({ status: 401, json: { success: false } }))
  await signIn(page)
  await expect(page.getByRole('heading', { name: 'Sign in' })).toBeVisible()
  await expect(page.getByRole('alert')).toHaveText('Your session expired. Sign in again to continue.')
})
