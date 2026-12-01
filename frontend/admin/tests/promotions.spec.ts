import { expect, test } from '@playwright/test'
import type { Page } from '@playwright/test'

const bot = {
  id: 9023146011, telegram_id: 123456701, name: 'Papilio Media',
  username: 'papilio_media_bot', connected: true, checked_at: '2026-11-26T09:14:00+00:00',
}
const feature = '/api/admin/telegram/bots/' + bot.id + '/promotions'
const channel = { id: 1764102910, chat_id: -1001240000123, username: 'papilio_news', title: 'Papilio News', active: true, banner_url: null }

async function openChannels(page: Page, locale: 'en' | 'fa' = 'en') {
  await page.addInitScript(language => localStorage.setItem('papilio-downloader.admin.locale', language), locale)
  await page.route('**/api/admin/auth/tokens', route => route.fulfill({
    json: { success: true, data: { access_token: 'test-access', refresh_token: 'test-refresh' } },
  }))
  await page.route('**/api/admin/account/me', route => route.fulfill({
    json: { success: true, data: { first_name: 'Test', last_name: 'Operator', mobile: '09121234567' } },
  }))
  await page.route('**/api/admin/telegram/bots?*', route => route.fulfill({
    json: { success: true, data: [bot], meta: { pager: { total_items: 1, total_pages: 1, has_prev: false, has_next: false }, filters: [] } },
  }))
  await page.goto('/#/bots')
  await page.locator('input[type=tel]').fill('09121234567')
  await page.locator('input[type=password]').fill('sample-password')
  await page.locator('form button[type=submit]').click()
  const trigger = page.getByRole('button', { name: locale === 'en' ? 'Promotions for Papilio Media' : 'تبلیغات بات Papilio Media' })
  await trigger.click()
  return { dialog: page.getByRole('dialog', { name: locale === 'en' ? 'Promotion channels' : 'کانال‌های تبلیغاتی' }), trigger }
}

test('pauses and activates a channel without deleting it or changing the banner', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 810 })
  let active = true
  const writes: boolean[] = []
  await page.route('**' + feature + '?*', route => route.fulfill({
    json: { success: true, data: [{ ...channel, active }], meta: { pager: { total_items: 1, total_pages: 1, has_prev: false, has_next: false }, filters: [] } },
  }))
  await page.route('**' + feature + '/' + channel.id, route => {
    expect(route.request().method()).toBe('PATCH')
    expect(route.request().headers().authorization).toBe('Bearer test-access')
    active = !active
    expect(route.request().postDataJSON()).toEqual({ active })
    writes.push(active)
    return route.fulfill({ json: { success: true, data: { ...channel, active } } })
  })
  const { dialog, trigger } = await openChannels(page)
  const row = dialog.getByRole('listitem').filter({ hasText: 'Papilio News' })
  await expect(row.getByText('Required', { exact: true })).toBeVisible()
  expect(await dialog.evaluate(element => element.scrollWidth - element.clientWidth)).toBeLessThanOrEqual(1)
  await row.getByRole('button', { name: 'Pause membership' }).click()
  await expect(row.getByText('Paused', { exact: true })).toBeVisible()
  await row.getByRole('button', { name: 'Require membership' }).click()
  await expect(row.getByText('Required', { exact: true })).toBeVisible()
  expect(writes).toEqual([false, true])
  await dialog.getByRole('button', { name: 'Close', exact: true }).click()
  await expect(trigger).toBeFocused()
})

test('shows a permission failure without pretending the list is empty', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 760 })
  await page.route('**' + feature + '?*', route => route.fulfill({ status: 403, json: { success: false } }))
  const { dialog } = await openChannels(page, 'fa')
  await expect(dialog.getByRole('alert')).toContainText('دسترسی مدیریت')
  await expect(dialog.getByText('کانالی ثبت نشده.')).toHaveCount(0)
  expect(await dialog.evaluate(element => element.scrollWidth - element.clientWidth)).toBeLessThanOrEqual(1)
})

test('uses server pages and requires a refresh after an unconfirmed update', async ({ page }) => {
  let active = false
  let requiredPermission = true
  const requestedPages: string[] = []
  const item = { ...channel, id: 1764102911, username: 'papilio_media', title: 'Papilio Media Channel' }
  await page.route('**' + feature + '?*', route => {
    const params = new URL(route.request().url()).searchParams
    const number = params.get('page')!
    requestedPages.push(number)
    expect(params.get('per_page')).toBe('20')
    return route.fulfill({ json: {
      success: true,
      data: number === '2' ? [{ ...item, active }] : [channel],
      meta: { pager: { total_items: 21, total_pages: 2, has_prev: number === '2', has_next: number === '1' }, filters: [] },
    } })
  })
  await page.route('**' + feature + '/' + item.id, async route => {
    if (requiredPermission) {
      await route.fulfill({ status: 409, json: { error: { message_code: 'promotion_bot_admin_required' } } })
    } else {
      active = true
      await route.abort('failed')
    }
  })

  const { dialog } = await openChannels(page)
  await dialog.getByRole('button', { name: 'Next page' }).click()
  await expect(dialog.getByText('Page 2 of 2')).toBeVisible()
  const row = dialog.getByRole('listitem').filter({ hasText: item.title })
  await row.getByRole('button', { name: 'Require membership' }).click()
  await expect(dialog.getByRole('alert')).toContainText('Make this bot an administrator')
  requiredPermission = false
  await row.getByRole('button', { name: 'Require membership' }).click()
  await expect(dialog.getByRole('alert')).toContainText('Check the list before trying again')
  await expect(row.getByRole('button', { name: 'Require membership' })).toBeDisabled()
  await dialog.getByRole('button', { name: 'Refresh channels' }).click()
  await expect(row.getByText('Required', { exact: true })).toBeVisible()
  expect(requestedPages).toEqual(['1', '2', '2'])
})

test('registers by username and saves an uploaded banner without a URL field', async ({ page }) => {
  let saved: typeof channel | undefined
  const path = `/admin/telegram/bots/${bot.id}/content/images/3210`
  const png = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aSMQAAAAASUVORK5CYII=', 'base64')
  let uploads = 0
  await page.route('**' + feature + '?*', route => route.fulfill({
    json: { success: true, data: saved ? [saved] : [],
      meta: { pager: { total_items: Number(!!saved), total_pages: Number(!!saved), has_prev: false, has_next: false }, filters: [] } },
  }))
  await page.route('**' + feature, route => {
    expect(route.request().method()).toBe('PUT')
    expect(route.request().postDataJSON()).toEqual({ username: '@papilio_news' })
    saved = { ...channel }
    return route.fulfill({ json: { success: true, data: saved } })
  })
  await page.route(`**/api/admin/telegram/bots/${bot.id}/content/images?*`, route => {
    uploads++
    expect(route.request().postDataBuffer()).toEqual(png)
    return route.fulfill({ status: 201, json: { success: true, data: { path } } })
  })
  await page.route('**/api' + path, route => route.fulfill({ contentType: 'image/png', body: png }))
  await page.route('**' + feature + '/' + channel.id, route => {
    expect(route.request().method()).toBe('PATCH')
    const data = route.request().postDataJSON()
    expect(data).toEqual({ banner_url: uploads === 1 && !saved?.banner_url ? path : null })
    saved = { ...channel, banner_url: data.banner_url }
    return route.fulfill({ json: { success: true, data: saved } })
  })

  const { dialog, trigger } = await openChannels(page)
  await dialog.getByRole('button', { name: 'Add channel' }).click()
  await dialog.getByLabel('Channel username').fill('@papilio_news')
  await dialog.getByRole('button', { name: 'Register channel' }).click()
  const row = dialog.getByRole('listitem').filter({ hasText: channel.title })
  await expect(row.getByText('Required', { exact: true })).toBeVisible()
  await row.getByRole('button', { name: 'Edit banner' }).click()
  await expect(dialog.locator('input[type=url]')).toHaveCount(0)
  await dialog.getByLabel('Banner image file').setInputFiles({ name: 'banner.png', mimeType: 'image/png', buffer: png })
  await expect(dialog.getByRole('img', { name: 'Banner preview' })).toHaveAttribute('src', /^blob:/)
  expect(uploads).toBe(0)
  await dialog.getByRole('button', { name: 'Save banner' }).click()
  await expect(dialog.getByText('Banner saved.')).toBeVisible()
  expect(uploads).toBe(1)
  await dialog.getByRole('button', { name: 'Close', exact: true }).click()
  await trigger.click()
  await row.getByRole('button', { name: 'Edit banner' }).click()
  await expect(dialog.getByRole('img', { name: 'Banner preview' })).toHaveAttribute('src', /^blob:/)
  await dialog.getByRole('button', { name: 'Remove image' }).click()
  await dialog.getByRole('button', { name: 'Save banner' }).click()
  await expect(dialog.getByText('Banner saved.')).toBeVisible()
  expect(saved?.banner_url).toBeNull()
  expect(uploads).toBe(1)
})

test('loads observed membership history and keeps an unknown status distinct from leaving', async ({ page }) => {
  const at = '2026-11-27T10:00:00Z'
  const membership = `**${feature}/${channel.id}/memberships`
  await page.route(`**${feature}/${channel.id}`, route => route.fulfill({ json: { success: true, data: channel } }))
  await page.route('**' + feature + '?*', route => route.fulfill({
    json: { success: true, data: [channel], meta: { pager: { total_items: 1, total_pages: 1, has_prev: false, has_next: false }, filters: [] } },
  }))
  await page.route(membership + '?*', route => {
    const id = new URL(route.request().url()).searchParams.get('telegram_user_id')
    const rows = id === '123456702' ? [] : [{ id: 513, update_id: 178, telegram_user_id: 123456701, is_member: false, observed_at: at }]
    return route.fulfill({ json: { success: true, data: rows, meta: { pager: { total_items: rows.length, total_pages: rows.length, has_prev: false, has_next: false }, filters: [] } } })
  })
  await page.route(membership + '/123456701', route => route.fulfill({
    json: { success: true, data: { telegram_user_id: 123456701, is_member: false, observed_at: at } },
  }))
  await page.route(membership + '/123456702', route => route.fulfill({ status: 404, json: { success: false } }))
  const { dialog } = await openChannels(page)
  await dialog.getByRole('button', { name: 'Memberships', exact: true }).click()
  await expect(dialog.getByRole('button', { name: 'Copy channel chat ID' })).toBeVisible()
  await dialog.getByLabel('Telegram user ID').fill('123456701')
  await dialog.getByRole('button', { name: 'Look up' }).click()
  await expect(dialog.getByText(/Latest observed status.*Not a member/)).toBeVisible()
  await dialog.getByLabel('Telegram user ID').fill('123456702')
  await dialog.getByRole('button', { name: 'Look up' }).click()
  await expect(dialog.getByText('No status has been recorded for this user.')).toBeVisible()
  await expect(dialog.getByText('No membership changes recorded.')).toBeVisible()
})
