import { expect, test } from '@playwright/test'
import type { Page } from '@playwright/test'

const firstUser = {
  id: 851214621, telegram_user_id: 413215621, first_name: 'Ava', last_name: 'Azadi', username: 'ava',
  created_at: '2026-11-27T08:00:00Z', last_started_at: '2026-11-27T09:00:00Z',
}
const anotherUser = { ...firstUser, id: 851214622, telegram_user_id: 413215622, first_name: 'Nima', username: null }
const noSources = { success: true, data: [] }
const noActivity = { jobs: 0, stored_jobs: 0, partial_jobs: 0, failed_jobs: 0, stored_files: 0, stored_bytes: 0 }
const pageMeta = (total: number, pages = 1, hasNext = false) => ({ pager: { total_items: total, total_pages: pages, has_prev: false, has_next: hasNext }, filters: [] })
async function signIn(page: Page, location = '/', locale = 'en') {
  await page.addInitScript(lang => localStorage.setItem('papilio-downloader.admin.locale', lang), locale)
  await page.route('**/api/admin/auth/tokens', route => route.fulfill({
    json: { success: true, data: { access_token: 'test-access', refresh_token: 'test-refresh' } },
  }))
  await page.route('**/api/admin/account/me', route => route.fulfill({
    json: { success: true, data: { first_name: 'Test', last_name: 'Operator', mobile: '09121234567' } },
  }))
  await page.goto(location)
  await page.locator('input[type=tel]').fill('09121234567')
  await page.locator('input[type=password]').fill('sample-password')
  await page.locator('form button[type=submit]').click()
}

test('shows real overview totals and navigates from user search to owned downloads', async ({ page }) => {
  await page.context().grantPermissions(['clipboard-read', 'clipboard-write'])
  const reads: string[] = []
  await page.route('**/api/admin/bot-users?*', route => {
    const query = new URL(route.request().url()).searchParams
    expect(route.request().headers().authorization).toBe('Bearer test-access')
    reads.push(query.get('q') ?? '')
    return route.fulfill({ json: { success: true,
      data: query.get('q') ? [firstUser] : [firstUser, anotherUser],
      meta: query.get('q') ? pageMeta(1) : pageMeta(41, 3, true),
    } })
  })
  await page.route('**/api/admin/bot-users/stats', route => route.fulfill({
    json: { success: true, data: [{ channel: 'youtube', download_count: 8, download_bytes: 1048576 },
      { channel: 'instagram', download_count: 3, download_bytes: 524288 }] },
  }))
  await page.route('**/api/admin/downloader/stats/series?*', route => route.fulfill({
    json: { success: true, data: [], meta: { totals: noActivity } },
  }))
  await page.route('**/api/admin/downloader/stats/sources?*', route => route.fulfill({ json: noSources }))
  await page.route('**/api/admin/bot-users/totals/batch?*', route => {
    const query = new URL(route.request().url()).searchParams
    expect(query.getAll('profile_ids')).toContain(String(firstUser.id))
    return route.fulfill({ json: { success: true, data: [
      { profile_id: firstUser.id, download_count: 8, download_bytes: 1048576 },
    ] } })
  })
  await page.route('**/api/admin/bot-users/' + firstUser.id, route => route.fulfill({ json: { success: true, data: firstUser } }))
  await page.route(`**/api/admin/bot-users/${firstUser.id}/downloads?*`, route => {
    expect(new URL(route.request().url()).searchParams.has('profile_id')).toBe(false)
    return route.fulfill({ json: { success: true, data: [{ id: 361, status: 'running' }], meta: { ...pageMeta(1), filters: [{ key: 'status', type: 'radio', options: [{ id: 'running', label: 'Running' }] }] } } })
  })
  await page.route('**/api/admin/downloader/jobs/361/process?*', route => {
    expect(new URL(route.request().url()).searchParams.get('profile_id')).toBe(String(firstUser.id))
    return route.fulfill({ json: { success: true, data: {
      id: 361, status: 'running', items: [], failure: null, complete_in: 12,
      progress: { position: 0, total_bytes: 1048576, received_bytes: 524288, uploaded_bytes: 262144,
        download_rate: null, upload_rate: null, observed_at: '2026-11-27T09:00:00Z' },
    } } })
  })

  await signIn(page)
  await expect(page.getByRole('heading', { name: 'Overview' })).toBeVisible()
  await expect(page.getByText('41', { exact: true })).toBeVisible()
  await expect(page.getByText('11', { exact: true })).toBeVisible()
  await expect(page.getByRole('row', { name: /YouTube/ })).toBeVisible()
  const navigation = page.getByRole('navigation', { name: 'Admin navigation' })
  await navigation.getByRole('link', { name: 'Users', exact: true }).click()
  const search = page.getByLabel('Search users')
  await search.fill('@ava')
  await page.getByRole('button', { name: 'Search', exact: true }).click()
  await expect(page.getByRole('row', { name: /Ava Azadi/ })).toContainText('1 MiB')
  await page.getByRole('row', { name: /Ava Azadi/ }).getByRole('button', { name: 'Copy Telegram ID' }).press('Enter')
  await expect.poll(() => page.evaluate(() => navigator.clipboard.readText())).toBe('413215621')
  await expect(page.getByText('Copied', { exact: true })).toBeVisible()
  await expect(page.getByRole('row', { name: /Nima/ })).toHaveCount(0)
  expect(reads).toContain('@ava')
  await page.getByRole('row', { name: /Ava Azadi/ }).getByRole('link', { name: 'Downloads' }).click()
  await expect(page).toHaveURL(/#\/downloads\/851214621$/)
  await expect(page.getByRole('row', { name: /361/ })).toContainText('Running')
  await page.getByRole('row', { name: /361/ }).getByRole('button', { name: 'Copy job ID' }).click()
  await expect.poll(() => page.evaluate(() => navigator.clipboard.readText())).toBe('361')
  await page.getByRole('button', { name: 'Details for job 361' }).click()
  await expect(page.getByText('12 s', { exact: true })).toBeVisible()
  await expect(page.getByText('512 KiB', { exact: true })).toBeVisible()
  await page.goBack()
  await expect(navigation.getByRole('link', { name: 'Users', exact: true })).toHaveAttribute('aria-current', 'page')
})

test('keeps Persian workspace navigation and shared inputs compact on mobile', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 780 })
  await page.route('**/api/admin/bot-users?*', route => route.fulfill({ status: 403, json: { success: false } }))
  await signIn(page, '/#/users', 'fa')
  const nav = page.getByRole('navigation', { name: 'منوی مدیریت' })
  await expect(nav.getByRole('link', { name: 'کاربران' })).toHaveAttribute('aria-current', 'page')
  await expect(page.getByRole('alert')).toContainText('دسترسی')
  await expect(page.getByText('کاربری پیدا نشد.')).toHaveCount(0)
  const input = page.getByLabel('جست‌وجوی کاربران')
  expect((await input.boundingBox())?.height).toBeLessThanOrEqual(36)
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(360)
})

test('filters only the selected user’s queue and confirms cancellation before mutation', async ({ page }) => {
  let state = 'ready'
  let cancellations = 0
  let queryStatus: string | null = null
  await page.route('**/api/admin/bot-users/' + firstUser.id, route => route.fulfill({ json: { success: true, data: firstUser } }))
  await page.route(`**/api/admin/bot-users/${firstUser.id}/downloads?*`, route => {
    const query = new URL(route.request().url()).searchParams
    expect(query.has('profile_id')).toBe(false)
    queryStatus = query.get('status')
    const found = !queryStatus || queryStatus === state
    return route.fulfill({ json: { success: true, data: found ? [{ id: 361, status: state }] : [], meta: { ...pageMeta(Number(found)), filters: [{ key: 'status', type: 'radio', options: [{ id: 'ready', label: 'Ready' }] }] } } })
  })
  await page.route('**/api/admin/downloader/jobs/361/process?*', route => route.fulfill({
    json: { success: true, data: { id: 361, status: state, complete_in: null, progress: null, failure: null, items: [] } },
  }))
  await page.route('**/api/admin/downloader/jobs/361/queue?*', route => {
    expect(route.request().method()).toBe('DELETE')
    expect(new URL(route.request().url()).searchParams.get('profile_id')).toBe(String(firstUser.id))
    expect(state).toBe('ready')
    cancellations++
    state = 'cancelled'
    return route.fulfill({ status: 204 })
  })
  await signIn(page, '/#/downloads/' + firstUser.id)
  await expect(page.getByRole('row', { name: /361/ })).toBeVisible()
  await page.getByRole('combobox', { name: 'Status' }).click()
  await page.getByRole('option', { name: 'Ready', exact: true }).click()
  await expect(page.getByRole('row', { name: /361/ })).toContainText('Ready')
  expect(queryStatus).toBe('ready')
  await page.getByRole('button', { name: 'Details for job 361' }).click()
  await page.getByRole('button', { name: 'Cancel before start' }).click()
  expect(cancellations).toBe(0)
  await page.getByRole('button', { name: 'Confirm cancellation' }).click()
  await expect(page.getByText('The queued request was cancelled.')).toBeVisible()
  await expect(page.getByText('No download requests match.')).toBeVisible()
  expect(cancellations).toBe(1)
})

test('loads the download statistics envelope, charts and source filter', async ({ page }) => {
  let requestedBucket = ''
  let requestedSource: string | null = null
  const counters = { stored_jobs: 3, partial_jobs: 2, failed_jobs: 1, stored_files: 7, stored_bytes: 6291456 }
  await page.route('**/api/admin/downloader/stats/sources?*', route => {
    const query = new URL(route.request().url()).searchParams
    expect(query.get('bucket')).toBeNull()
    const data = query.get('channel') === 'instagram' ? [] : [{ channel: 'youtube', totals: { jobs: 6, ...counters } }]
    return route.fulfill({ json: { success: true, data } })
  })
  await page.route('**/api/admin/downloader/stats/series?*', route => {
    const request = route.request()
    const query = new URL(request.url()).searchParams
    expect(request.headers().authorization).toBe('Bearer test-access')
    requestedBucket = query.get('bucket') ?? ''
    requestedSource = query.get('channel')
    const step = requestedBucket === 'hour' ? 3_600_000 : 86_400_000
    const stamp = new Date(Math.floor(Date.parse(query.get('to_at') ?? '') / step) * step).toISOString()
    const empty = requestedSource === 'instagram'
    return route.fulfill({ json: {
      success: true,
      data: empty ? [] : [{ bucket_at: stamp, channel: 'youtube', ...counters }],
      meta: { bucket: requestedBucket, channel: requestedSource,
        totals: empty ? noActivity : { jobs: 6, ...counters },
      },
    } })
  })

  await signIn(page, '/#/stats')
  await expect(page.getByRole('navigation').getByRole('link', { name: 'Stats' })).toHaveAttribute('aria-current', 'page')
  await expect(page.getByRole('heading', { name: 'Download statistics' })).toBeVisible()
  await expect(page.locator('.stats-metrics dd').first()).toHaveText('6')
  const trend = page.getByRole('figure', { name: 'Results over time' })
  await expect(trend).toBeVisible()
  await expect(trend.locator('polyline')).toHaveCount(3)
  await expect(trend.locator('polyline').first()).toHaveAttribute('points', /[0-9],[0-9].* /)
  const selected = trend.locator('.trend-bucket[tabindex="0"]')
  await selected.focus()
  await selected.press('Home')
  await expect(trend.getByRole('status')).toContainText('No results recorded at this time.')
  await selected.press('End')
  await expect(trend.getByRole('status')).toContainText('Stored')
  await trend.getByRole('button', { name: 'Volume', exact: true }).click()
  const volume = page.getByRole('figure', { name: 'Volume over time' })
  await expect(volume.getByRole('status')).toContainText('6 MiB')
  await expect(volume.locator('polyline')).toHaveCount(1)
  const youtube = page.getByRole('row', { name: /YouTube/ })
  await expect(youtube).toContainText('6 MiB')
  await expect(youtube.locator('[data-channel="youtube"] svg')).toBeVisible()
  expect(requestedBucket).toBe('day')
  await page.getByRole('combobox', { name: 'Time range' }).click()
  await page.getByRole('option', { name: 'Last 24 hours' }).click()
  await expect.poll(() => requestedBucket).toBe('hour')
  await page.getByRole('combobox', { name: 'Source' }).click()
  await expect(page.getByRole('option', { name: 'Instagram' }).locator('[data-channel="instagram"] svg')).toBeVisible()
  await page.getByRole('option', { name: 'Instagram' }).click()
  await expect(page.getByText('No completed jobs were recorded in this range.')).toBeVisible()
  expect(requestedSource).toBe('instagram')
  await expect(page.locator('.stats-metrics dd').first()).toHaveText('0')
  await expect(page.getByRole('figure')).toHaveCount(0)
})

test('keeps statistics filters and totals compact in Persian', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 780 })
  await page.route('**/api/admin/downloader/stats/series?*', route => route.fulfill({
    json: { success: true, data: [], meta: { totals: noActivity } },
  }))
  await page.route('**/api/admin/downloader/stats/sources?*', route => route.fulfill({ json: noSources }))
  await signIn(page, '/#/stats', 'fa')
  await expect(page.getByRole('heading', { name: 'آمار دانلود' })).toBeVisible()
  await expect(page.getByText('در این بازه نتیجه‌ای برای دانلود ثبت نشده است.')).toBeVisible()
  const selector = page.getByRole('combobox', { name: 'بازهٔ زمانی' })
  expect((await selector.boundingBox())?.height).toBeLessThanOrEqual(36)
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(360)
})

test('shows download activity even without Telegram deliveries and keeps identifiers intact', async ({ page }) => {
  await page.route('**/api/admin/bot-users?*', route => route.fulfill({
    json: { success: true, data: [firstUser], meta: pageMeta(41, 3, true) },
  }))
  await page.route('**/api/admin/bot-users/stats', route => route.fulfill({
    json: { success: true, data: [] },
  }))
  await page.route('**/api/admin/bot-users/totals/batch?*', route => route.fulfill({
    json: { success: true, data: [{ profile_id: firstUser.id, download_count: 0, download_bytes: 0 }] },
  }))
  const counters = { stored_jobs: 3, partial_jobs: 1, failed_jobs: 2, stored_files: 4, stored_bytes: 1048576 }
  await page.route('**/api/admin/downloader/stats/sources?*', route => route.fulfill({
    json: { success: true, data: [{ channel: 'youtube', totals: { jobs: 6, ...counters } }] },
  }))
  await page.route('**/api/admin/downloader/stats/series?*', route => {
    const query = new URL(route.request().url()).searchParams
    if (query.get('bucket') === 'hour') return route.fulfill({ status: 503, json: { success: false } })
    expect(query.get('bucket')).toBe('day')
    const stamp = new Date(Math.floor(Date.parse(query.get('to_at') ?? '') / 86_400_000) * 86_400_000).toISOString()
    return route.fulfill({ json: {
      success: true, data: [{ bucket_at: stamp, channel: 'youtube', ...counters }],
      meta: { totals: { jobs: 6, ...counters } },
    } })
  })

  await signIn(page)
  await expect(page.getByRole('figure', { name: 'Results over time' })).toBeVisible()
  await expect(page.getByRole('region', { name: 'Top sources' })).toContainText('YouTube')
  await expect(page.getByRole('region', { name: 'Top sources' }).locator('.channel-mark[data-channel="youtube"] svg')).toBeVisible()
  await expect(page.getByRole('region', { name: 'Telegram deliveries' })).toContainText('No confirmed downloads yet.')
  await page.getByRole('combobox', { name: 'Time range' }).click()
  await page.getByRole('option', { name: 'Last 24 hours' }).click()
  await expect(page.getByRole('alert')).toContainText('Statistics could not be loaded.')
  await expect(page.getByRole('region', { name: 'Top sources' })).toContainText('YouTube')
  await page.getByRole('link', { name: 'Users', exact: true }).click()
  const user = page.getByRole('row', { name: /Ava Azadi/ })
  await expect(user.getByRole('cell', { name: /413215621/ }).getByText('413215621', { exact: true })).toBeVisible()
  await expect(user).not.toContainText('413,215,621')
  await page.setViewportSize({ width: 360, height: 800 })
  await expect(user.getByText('413215621', { exact: true }).filter({ visible: true })).toBeVisible()
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(360)
})
