import { expect, test } from '@playwright/test'
import type { Page } from '@playwright/test'

async function signIn(page: Page, locale: 'en' | 'fa', profile: 'PAPILIO_PREVIEW_AVA' | 'PAPILIO_PREVIEW_NIMA' | 'PAPILIO_PREVIEW_SARA') {
  const { PAPILIO_PREVIEW_MOBILE: mobile, PAPILIO_PREVIEW_PASSWORD: password } = process.env
  const profileId = process.env[profile]
  if (mobile === undefined || password === undefined || !profileId) {
    throw new Error('Live tests need a local preview account and seeded profile IDs.')
  }
  await page.addInitScript(lang => localStorage.setItem('papilio-downloader.admin.locale', lang), locale)
  await page.goto('/#/downloads/' + profileId)
  await page.locator('input[type=tel]').fill(mobile)
  await page.locator('input[type=password]').fill(password)
  await page.locator('form button[type=submit]').click()
}

test('queues one link and mixed text through the real API and keeps rejected rows', async ({ page }) => {
  await signIn(page, 'en', 'PAPILIO_PREVIEW_AVA')
  await expect(page.getByRole('heading', { name: 'Request list' })).toBeVisible()
  await page.getByRole('combobox', { name: 'Status' }).click()
  await page.getByRole('option', { name: 'Failed', exact: true }).click()

  await page.getByRole('button', { name: 'Register download' }).click()
  const link = page.getByRole('textbox', { name: 'Download link' })
  await expect(link).toBeFocused()
  await link.fill('youtu.be/jNQXAC9IVRw')
  const [single] = await Promise.all([
    page.waitForResponse(response => response.url().endsWith('/api/admin/downloader/jobs') && response.request().method() === 'POST'),
    page.getByRole('button', { name: 'Queue download' }).click(),
  ])
  expect(single.status()).toBe(202)
  const singleId = String((await single.json()).data.id)
  const results = page.getByRole('table', { name: 'Submission results' })
  await expect(results.getByRole('row', { name: new RegExp(singleId) })).toContainText('Accepted')
  await expect(page.getByRole('table', { name: 'Request list' }).getByRole('row', { name: new RegExp(singleId) })).toContainText('Ready')
  await expect(page.getByRole('combobox', { name: 'Status' })).toHaveText('All statuses')

  await page.getByRole('radio', { name: 'Multiple links' }).check()
  const text = page.getByRole('textbox', { name: 'Paste text with links' })
  await text.fill('🎬 https://youtu.be/jNQXAC9IVRw\n🛑 https://localhost/blocked.mp4\nhttps://youtu.be/dQw4w9WgXcQ')
  const [mixed] = await Promise.all([
    page.waitForResponse(response => response.url().endsWith('/api/admin/downloader/jobs/text') && response.request().method() === 'POST'),
    page.getByRole('button', { name: 'Queue download' }).click(),
  ])
  expect(mixed.status()).toBe(202)
  const rows = (await mixed.json()).data
  expect(rows.map((row: { error: string | null }) => row.error)).toEqual([null, 'unsafe_destination', null])
  await expect(results.getByRole('row').nth(1)).toContainText('Line 1, column 3')
  await expect(results.getByRole('row').nth(1)).toContainText('jNQXAC9IVRw')
  await expect(results.getByRole('row').nth(2)).toContainText('Unsafe destination.')
  await expect(results.getByRole('row').nth(3)).toContainText('Accepted')
  await expect(text).toHaveValue('')
  const requests = page.getByRole('table', { name: 'Request list' })
  for (const offset of [0, 2]) {
    await expect(requests.getByRole('row', { name: new RegExp(String(rows[offset].download_id)) })).toContainText('Ready')
  }

  const rejectedInput = 'https://localhost/first.mp4\nhttp://127.0.0.1/second.mp4'
  await text.fill(rejectedInput)
  const [rejected] = await Promise.all([
    page.waitForResponse(response => response.url().endsWith('/api/admin/downloader/jobs/text') && response.request().method() === 'POST'),
    page.getByRole('button', { name: 'Queue download' }).click(),
  ])
  expect(rejected.status()).toBe(400)
  await expect(results.getByText('Unsafe destination.', { exact: true })).toHaveCount(2)
  await expect(text).toHaveValue(rejectedInput)
  await expect(requests.getByRole('row', { name: new RegExp(singleId) })).toContainText('Ready')

  await text.fill('No links in this note')
  await page.getByRole('button', { name: 'Queue download' }).click()
  await expect(page.getByText('No download links were found in this text.')).toBeVisible()
  await expect(results).toHaveCount(0)
})

test('uses the real validation response in a compact Persian mobile form', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 780 })
  await signIn(page, 'fa', 'PAPILIO_PREVIEW_NIMA')
  const open = page.getByRole('button', { name: 'ثبت دانلود' })
  await open.click()
  const link = page.getByRole('textbox', { name: 'لینک دانلود' })
  await expect(link).toHaveAttribute('dir', 'ltr')
  expect((await link.boundingBox())?.height).toBeLessThanOrEqual(36)
  await link.fill('https://localhost/blocked.mp4')
  const [rejected] = await Promise.all([
    page.waitForResponse(response => response.url().endsWith('/api/admin/downloader/jobs') && response.request().method() === 'POST'),
    page.getByRole('button', { name: 'افزودن به صف' }).click(),
  ])
  expect(rejected.status()).toBe(400)
  await expect(page.getByRole('alert')).toContainText('مقصد لینک امن نیست')
  await expect(link).toHaveValue('https://localhost/blocked.mp4')
  await page.getByRole('radio', { name: 'چند لینک' }).check()
  await page.getByRole('textbox', { name: 'متن حاوی لینک‌ها' }).fill('https://localhost/blocked.mp4')
  await page.getByRole('button', { name: 'افزودن به صف' }).click()
  const results = page.getByRole('table', { name: 'نتیجهٔ ثبت' })
  await expect(results.getByText('مقصد لینک امن نیست.')).toBeVisible()
  expect(await results.evaluate(table => {
    const wrapper = table.parentElement
    return wrapper !== null && wrapper.scrollWidth <= wrapper.clientWidth
  })).toBe(true)
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(360)
  await page.getByRole('button', { name: 'بستن فرم ثبت' }).click()
  await expect(open).toBeFocused()
})


test('does not resend a saved request when the browser loses its response', async ({ page }) => {
  await signIn(page, 'en', 'PAPILIO_PREVIEW_SARA')
  await page.getByRole('button', { name: 'Register download' }).click()
  const input = page.getByRole('textbox', { name: 'Download link' })
  await input.fill('https://youtu.be/jNQXAC9IVRw')
  let posts = 0
  let jobId = ''
  await page.route('**/api/admin/downloader/jobs', async route => {
    if (route.request().method() !== 'POST') return route.continue()
    posts++
    const saved = await route.fetch({ maxRetries: 0 })
    expect(saved.status()).toBe(202)
    jobId = String((await saved.json()).data.id)
    await route.abort('failed')
  })
  await page.getByRole('button', { name: 'Queue download' }).click()
  await expect(page.getByRole('alert')).toContainText('The result could not be confirmed.')
  await expect(input).toHaveValue('https://youtu.be/jNQXAC9IVRw')
  expect(jobId).not.toBe('')
  await expect(page.getByRole('table', { name: 'Request list' }).getByRole('row', { name: new RegExp(jobId) })).toContainText('Ready')
  expect(posts).toBe(1)
})
