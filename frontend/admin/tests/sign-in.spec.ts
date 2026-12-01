import { expect, test } from '@playwright/test'

const persianFlag = /\/ir-lion-and-sun(?:-[\w-]+)?\.svg$/

test('changes language with the keyboard and keeps a narrow layout readable', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/')
  await expect(page.locator('html')).toHaveAttribute('dir', 'rtl')
  const illustration = page.locator('.auth-visual img')
  await expect(illustration).toHaveAttribute('src', /media-still-life[^/]*\.webp$/)
  await expect(illustration).not.toHaveJSProperty('naturalWidth', 0)
  await page.getByLabel('شماره موبایل').fill('٠٩١٢ 123 ۴۵۶۷')
  await expect(page.getByLabel('شماره موبایل')).toHaveValue('۰۹۱۲ ۱۲۳ ۴۵۶۷')
  const language = page.getByRole('combobox', { name: 'زبان پنل' })
  await expect(language.locator('img')).toHaveAttribute('src', persianFlag)
  await expect(language.locator('img')).not.toHaveJSProperty('naturalWidth', 0)
  await language.focus()
  await language.press('Enter')
  const english = page.getByRole('option', { name: 'English' })
  const persian = page.getByRole('option', { name: 'فارسی' })
  await expect(persian.locator('img')).toHaveAttribute('src', persianFlag)
  await expect(english.locator('img')).not.toHaveJSProperty('naturalWidth', 0)
  const englishFlag = await english.locator('img').getAttribute('src') ?? ''
  expect(englishFlag).not.toEqual(await persian.locator('img').getAttribute('src'))
  await page.keyboard.press('Escape')
  await expect(language).toBeFocused()
  await language.press('Enter')
  await expect(page.getByRole('option', { name: /فارسی/ })).toBeFocused()
  await page.keyboard.press('ArrowDown')
  await expect(english).toBeFocused()
  await page.keyboard.press('Enter')
  await expect(page.locator('html')).toHaveAttribute('dir', 'ltr')
  await expect(page.getByRole('combobox', { name: 'Panel language' }).locator('img')).toHaveAttribute('src', englishFlag)
  await expect(page.getByRole('heading', { name: 'Sign in' })).toBeVisible()
  await expect(page.getByLabel('Mobile number')).toHaveValue('0912 123 4567')
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390)
  await page.reload()
  await expect(page.locator('html')).toHaveAttribute('lang', 'en')
})

test('validates fields, preserves password visibility controls and normalizes Persian digits', async ({ page }) => {
  await page.goto('/')
  const mobile = page.getByLabel('شماره موبایل')
  const password = page.getByLabel('رمز عبور', { exact: true })
  const submit = page.getByRole('button', { name: 'ورود به پنل' })
  expect((await submit.boundingBox())?.height).toBeLessThanOrEqual(36)
  const fieldWidth = await mobile.evaluate(element => element.closest('.field')?.clientWidth ?? 0)
  expect((await submit.boundingBox())?.width).toBeLessThan(fieldWidth / 2)
  await submit.click()
  await expect(mobile).toBeFocused()
  await expect(mobile).toHaveAttribute('aria-invalid', 'true')
  await mobile.fill('0912 123 4567')
  await expect(mobile).toHaveValue('۰۹۱۲ ۱۲۳ ۴۵۶۷')
  await expect(mobile).toHaveCSS('text-align', 'right')
  await mobile.evaluate((element: HTMLInputElement) => element.setSelectionRange(2, 3))
  await mobile.press('1')
  await expect(mobile).toHaveValue('۰۹۱۲ ۱۲۳ ۴۵۶۷')
  expect(await mobile.evaluate((element: HTMLInputElement) => element.selectionStart)).toBe(3)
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
  await page.route('**/api/admin/telegram/bots?*', (route) =>
    route.fulfill({ json: { success: true, data: [], meta: { pager: { total_items: 0, total_pages: 0, has_prev: false, has_next: false }, filters: [] } } }))
  await page.route('**/api/admin/auth/refresh-tokens', async (route) => {
    expect(route.request().method()).toBe('DELETE')
    expect(route.request().postDataJSON()).toEqual({ refresh_token: 'browser-test-refresh' })
    await route.fulfill({ json: { success: true } })
  })
  await page.goto('/#/bots')
  await page.getByLabel('Mobile number').fill('09121234567')
  await page.getByLabel('Password', { exact: true }).fill('sample-password')
  await page.getByRole('button', { name: 'Sign in to panel' }).click()
  await expect(page.getByRole('heading', { name: 'Telegram bots' })).toBeVisible()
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
  const motion = await page.locator('.site-header').evaluate((element) => {
    const style = getComputedStyle(element)
    return { name: style.animationName, duration: Number.parseFloat(style.animationDuration) }
  })
  expect(motion.name).toBe('surface-in')
  expect(motion.duration).toBeLessThan(0.01)
  await page.reload()
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark')
  await expect(page.getByRole('button', { name: 'حالت روشن' })).toBeVisible()
})

test('rotates once for concurrent expired requests and keeps the new pair in memory', async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem('papilio-downloader.admin.locale', 'en'))
  let rotations = 0
  let oldRequests = 0
  let profileReads = 0
  const pager = { total_items: 0, total_pages: 0, has_prev: false, has_next: false }
  await page.route('**/api/admin/auth/tokens', route => route.fulfill({
    json: { success: true, data: { access_token: 'first-admin-access', refresh_token: 'first-admin-refresh' } },
  }))
  await page.route('**/api/admin/account/me', route => {
    if (profileReads++ > 0 && route.request().headers().authorization === 'Bearer first-admin-access') {
      oldRequests++
      return route.fulfill({ status: 401, json: { success: false, message_code: 'token_expired' } })
    }
    return route.fulfill({ json: { success: true, data: { first_name: 'Test', last_name: 'Operator', mobile: '09121234567' } } })
  })
  await page.route('**/api/admin/account/me/sessions?*', route => {
    const bearer = route.request().headers().authorization
    if (bearer === 'Bearer first-admin-access') {
      oldRequests++
      return route.fulfill({ status: 401, json: { success: false, message_code: 'token_expired' } })
    }
    expect(bearer).toBe('Bearer second-admin-access')
    return route.fulfill({ json: { success: true, data: [], meta: { pager, filters: [] } } })
  })
  await page.route('**/api/admin/auth/refresh-tokens', async route => {
    if (route.request().method() === 'POST') {
      rotations++
      await expect.poll(() => oldRequests).toBe(2)
      expect(route.request().postDataJSON()).toEqual({ refresh_token: 'first-admin-refresh' })
      return route.fulfill({ json: { success: true, data: { access_token: 'second-admin-access', refresh_token: 'second-admin-refresh' } } })
    }
    expect(route.request().postDataJSON()).toEqual({ refresh_token: 'second-admin-refresh' })
    return route.fulfill({ json: { success: true } })
  })
  await page.goto('/#/account')
  await page.locator('input[type=tel]').fill('09121234567')
  await page.locator('input[type=password]').fill('sample-password')
  await page.locator('form button[type=submit]').click()
  await expect(page.getByText('No active sessions.')).toBeVisible()
  expect(rotations).toBe(1)
  expect(oldRequests).toBe(2)
  expect(await page.evaluate(() => JSON.stringify([localStorage, sessionStorage]))).not.toContain('second-admin-')
  await page.getByRole('button', { name: 'Sign out' }).click()
  await expect(page.getByRole('heading', { name: 'Sign in' })).toBeVisible()
})
