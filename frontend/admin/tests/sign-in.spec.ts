import { expect, test } from '@playwright/test'

test('changes language with the keyboard and keeps a narrow layout readable', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/')
  await expect(page.locator('html')).toHaveAttribute('dir', 'rtl')
  const language = page.getByRole('combobox', { name: 'زبان پنل' })
  await language.focus()
  await language.press('Enter')
  await expect(page.getByRole('option', { name: /English/ })).toBeVisible()
  await page.keyboard.press('Escape')
  await expect(language).toBeFocused()
  await language.press('Enter')
  await expect(page.getByRole('option', { name: /فارسی/ })).toBeFocused()
  await page.keyboard.press('ArrowDown')
  await page.keyboard.press('Enter')
  await expect(page.locator('html')).toHaveAttribute('dir', 'ltr')
  await expect(page.getByRole('heading', { name: 'Sign in' })).toBeVisible()
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390)
  await page.reload()
  await expect(page.locator('html')).toHaveAttribute('lang', 'en')
})

test('validates fields, preserves password visibility controls and normalizes Persian digits', async ({ page }) => {
  await page.goto('/')
  const mobile = page.getByLabel('شماره موبایل')
  const password = page.getByLabel('رمز عبور', { exact: true })
  await page.getByRole('button', { name: 'ورود به پنل' }).click()
  await expect(mobile).toBeFocused()
  await expect(mobile).toHaveAttribute('aria-invalid', 'true')
  await mobile.fill('۰۹۱۲ ۱۲۳ ۴۵۶۷')
  await password.fill('sample-password')
  await page.getByRole('button', { name: 'نمایش رمز عبور' }).click()
  await expect(password).toHaveAttribute('type', 'text')
  await page.getByRole('button', { name: 'پنهان کردن رمز عبور' }).click()
  await expect(password).toHaveAttribute('type', 'password')

  await page.route('**/api/admin/auth/tokens', async (route) => {
    expect(route.request().postDataJSON()).toEqual({ mobile: '09121234567', password: 'sample-password' })
    await route.fulfill({ status: 401, json: { success: false } })
  })
  await page.getByRole('button', { name: 'ورود به پنل' }).click()
  await expect(page.getByRole('alert')).toHaveText('شماره موبایل یا رمز عبور درست نیست.')
  await expect(mobile).toHaveValue('۰۹۱۲ ۱۲۳ ۴۵۶۷')
})

test('uses bearer authentication and revokes the session without persisting tokens', async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem('papilio-downloader.admin.locale', 'en'))
  await page.route('**/api/admin/auth/tokens', async (route) => {
    await route.fulfill({ json: { success: true, data: { access_token: 'browser-test-access', refresh_token: 'browser-test-refresh' } } })
  })
  await page.route('**/api/admin/account/me', async (route) => {
    expect(route.request().headers().authorization).toBe('Bearer browser-test-access')
    await route.fulfill({ json: { success: true, data: { first_name: 'Test', last_name: 'Operator', mobile: '09121234567' } } })
  })
  await page.route('**/api/admin/auth/refresh-tokens', async (route) => {
    expect(route.request().method()).toBe('DELETE')
    expect(route.request().postDataJSON()).toEqual({ refresh_token: 'browser-test-refresh' })
    await route.fulfill({ json: { success: true } })
  })
  await page.goto('/')
  await page.getByLabel('Mobile number').fill('09121234567')
  await page.getByLabel('Password', { exact: true }).fill('sample-password')
  await page.getByRole('button', { name: 'Sign in to panel' }).click()
  await expect(page.getByRole('heading', { name: 'You’re signed in' })).toBeVisible()
  await expect(page.getByText('Test Operator')).toBeVisible()
  expect(await page.evaluate(() => JSON.stringify([localStorage, sessionStorage]))).not.toContain('browser-test-')
  await page.getByRole('button', { name: 'Sign out' }).click()
  await expect(page.getByRole('heading', { name: 'Sign in' })).toBeVisible()
})

test('keeps the selected theme and honors reduced motion', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.goto('/')
  await page.getByRole('button', { name: 'حالت تیره' }).click()
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark')
  const duration = await page.locator('.orbit-tile').evaluate((element) =>
    Number.parseFloat(getComputedStyle(element).animationDuration),
  )
  expect(duration).toBeLessThan(0.01)
  await page.reload()
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark')
  await expect(page.getByRole('button', { name: 'حالت روشن' })).toBeVisible()
})
