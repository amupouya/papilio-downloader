import { readFile } from 'node:fs/promises'
import { gzipSync } from 'node:zlib'
import { expect, test } from '@playwright/test'
import type { Page } from '@playwright/test'

const bot = {
  id: 9023146011, telegram_id: 123456701, name: 'Papilio Media', username: 'papilio_media_bot',
  connected: true, checked_at: '2026-11-26T09:14:00+00:00',
}
const base = `/api/admin/telegram/bots/${bot.id}`

async function openAppearance(page: Page, locale = 'en') {
  await page.addInitScript(language => localStorage.setItem('papilio-downloader.admin.locale', language), locale)
  await page.route('**/api/admin/auth/tokens', route => route.fulfill({
    json: { success: true, data: { access_token: 'test-access', refresh_token: 'test-refresh' } },
  }))
  await page.route('**/api/admin/account/me', route => route.fulfill({
    json: { success: true, data: { first_name: 'Test', last_name: 'Operator', mobile: '09121234567' } },
  }))
  await page.route('**/api/admin/telegram/bots?*', route => route.fulfill({
    json: { success: true, data: [bot],
      meta: { total_items: 1, total_pages: 1, has_prev: false, has_next: false } },
  }))
  await page.route(`**${base}/buttons`, route => route.fulfill({ json: { success: true, data: [
    { key: 'search', group: 'menu', default_emoji: '🔎', default_style: 'primary' },
    { key: 'help', group: 'menu', default_emoji: '❔', default_style: null },
    { key: 'search_youtube', group: 'search', default_emoji: '▶', default_style: null },
    { key: 'search_soundcloud', group: 'search', default_emoji: '♫', default_style: null },
    { key: 'search_pinterest', group: 'search', default_emoji: '✦', default_style: null },
    { key: 'download_status', group: 'downloads', default_emoji: '◉', default_style: null },
  ] } }))
  await page.goto('/#/bots')
  await page.locator('input[type=tel]').fill('09121234567')
  await page.locator('input[type=password]').fill('sample-password')
  await page.locator('form button[type=submit]').click()
  const trigger = page.getByRole('button', { name: locale === 'fa' ? /ظاهر.*Papilio Media/ : /Appearance for Papilio Media/ })
  await trigger.click()
  const dialog = page.getByRole('dialog', { name: locale === 'fa' ? 'ظاهر بات' : 'Bot appearance' })
  await expect(dialog).toBeVisible()
  return { dialog, trigger }
}

test('keeps an existing welcome image until it is explicitly removed', async ({ page }) => {
  let changes = 0
  let stored = { texts: { welcome: 'Welcome back', help: 'Send a link', legacy: 'Keep this' },
    images: { welcome: 'https://assets.example.test/welcome.png', legacy: 'https://assets.example.test/old.png' } }
  await page.route('https://assets.example.test/**', route => route.fulfill({ status: 404 }))
  await page.route(`**${base}/content`, async route => {
    expect(route.request().headers().authorization).toBe('Bearer test-access')
    if (route.request().method() === 'PUT') {
      changes++
      const input = route.request().postDataJSON()
      expect(input).toEqual({
        texts: { welcome: 'سلام به همه', legacy: 'Keep this' },
        images: changes === 1 ? {
          welcome: 'https://assets.example.test/welcome.png', legacy: 'https://assets.example.test/old.png',
        } : { legacy: 'https://assets.example.test/old.png' },
      })
      stored = input
    }
    await route.fulfill({ json: { success: true, data: stored } })
  })
  const { dialog, trigger } = await openAppearance(page)
  const welcome = dialog.getByRole('textbox', { name: 'Welcome message', exact: true })
  const help = dialog.getByRole('textbox', { name: 'Help message', exact: true })
  await expect(welcome).toHaveText('Welcome back')
  await expect(dialog.getByRole('button', { name: 'Replace image' })).toBeVisible()
  await welcome.fill('سلام به همه')
  await dialog.getByRole('tab', { name: 'Help message', exact: true }).click()
  await help.fill('')
  await dialog.getByRole('tab', { name: 'Welcome message', exact: true }).click()
  await expect(dialog.getByRole('region', { name: 'Message preview' }).getByText('سلام به همه', { exact: true })).toBeVisible()
  await dialog.getByRole('button', { name: 'Save messages' }).click()
  await expect(dialog.getByRole('status')).toContainText('Messages saved')
  await dialog.getByRole('button', { name: 'Close' }).click()
  await expect(trigger).toBeFocused()
  await trigger.click()
  await expect(welcome).toHaveText('سلام به همه')
  await dialog.getByRole('tab', { name: 'Help message', exact: true }).click()
  await expect(help).toHaveText('')
  expect(changes).toBe(1)
  await dialog.getByRole('tab', { name: 'Welcome message', exact: true }).click()
  await dialog.getByRole('button', { name: 'Remove image' }).click()
  await expect(dialog.getByRole('button', { name: 'Choose image' })).toBeVisible()
  await dialog.getByRole('button', { name: 'Save messages' }).click()
  await expect(dialog.getByRole('status')).toContainText('Messages saved')
  expect(changes).toBe(2)
})

test('previews an authenticated custom emoji and preserves the chosen normal fallback', async ({ page }) => {
  let saved = false
  let previews = 0
  const id = '5898765432101234567'
  const prefs = { key: 'search', bot_id: bot.id, style: 'success', emoji: '✅', custom_emoji_id: id }
  const png = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aSM0AAAAASUVORK5CYII=', 'base64')
  await page.route(`**${base}/content`, route => route.fulfill({ status: 404 }))
  await page.route(`**${base}`, route => route.fulfill({ json: { success: true, data: { ...bot, owner_premium: true } } }))
  await page.route(`**${base}/buttons/search`, async route => {
    if (route.request().method() === 'GET') {
      await route.fulfill({ status: 404 })
    } else {
      expect(route.request().postDataJSON()).toEqual({ style: 'success', emoji: '✅', custom_emoji_id: id })
      saved = true
      await route.fulfill({ json: { success: true, data: prefs } })
    }
  })
  await page.route(`**${base}/buttons/search/appearance`, route => {
    expect(saved).toBe(true)
    return route.fulfill({ json: { success: true, data: { style: 'success', emoji: null, icon_custom_emoji_id: id } } })
  })
  await page.route('**/api/admin/telegram/emoji/standard', route =>
    route.fulfill({ json: { success: true, data: { choices: ['✅', '✨'] } } }))
  await page.route(`**${base}/emoji/sets/sky_pack`, route => route.fulfill({ json: {
    success: true, data: {
      name: 'sky_pack', title: 'Sky Pack', kind: 'custom_emoji',
      items: [{ id: 'cloud-thumb', emoji: '☁️', custom_emoji_id: id, preview_available: true }],
    },
  } }))
  await page.route(`**${base}/emoji/sets/sky_pack/previews/cloud-thumb?motion=true`, route => {
    previews++
    expect(route.request().headers().authorization).toBe('Bearer test-access')
    return route.fulfill({ body: png, contentType: 'image/png' })
  })

  const { dialog } = await openAppearance(page)
  await expect(dialog.getByRole('textbox', { name: 'Welcome message', exact: true })).toHaveText('')
  await dialog.getByRole('tab', { name: 'Buttons' }).click()
  await expect(dialog.getByText('Custom emoji available')).toBeVisible()
  const color = dialog.getByRole('combobox', { name: 'Button color' })
  await color.click()
  const green = page.getByRole('option', { name: 'Green' })
  await expect(green).toBeVisible()
  await green.click()
  await expect(color).toHaveText('Green')
  await dialog.getByRole('button', { name: 'Choose emoji' }).click()
  await dialog.getByRole('button', { name: '✅' }).click()
  await dialog.getByRole('button', { name: 'Telegram pack', exact: true }).click()
  await dialog.getByLabel('Custom emoji set name').fill('https://t.me/addemoji/sky_pack')
  await dialog.getByRole('button', { name: 'Open set' }).click()
  await dialog.getByRole('button', { name: 'Preview ☁️ (1)' }).click()
  const thumbnail = dialog.getByRole('img', { name: 'Preview' })
  await expect(thumbnail).toHaveAttribute('src', /^blob:/)
  await expect.poll(() => thumbnail.evaluate(image => (image as HTMLImageElement).naturalWidth)).toBeGreaterThan(0)
  expect(previews).toBe(1)
  await dialog.getByRole('button', { name: 'Use this emoji' }).click()
  await expect(dialog.getByText(`Custom emoji ${id}`)).toBeVisible()
  expect(saved).toBe(false)
  await dialog.getByRole('button', { name: 'Save button' }).click()
  await expect(dialog.getByRole('status')).toContainText('Button saved')
  await expect(dialog.getByText('Saved appearance')).toBeVisible()
})

test('keeps the Persian dialog usable on mobile and shows the actual fallback for a non-Premium account', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 760 })
  await page.route(`**${base}/content`, route => route.fulfill({ status: 403 }))
  await page.route(`**${base}`, route => route.fulfill({ json: { success: true, data: { ...bot, owner_premium: false } } }))
  await page.route(`**${base}/buttons/search`, route => route.fulfill({ json: {
    success: true, data: { key: 'search', bot_id: bot.id, style: 'primary', emoji: '✅', custom_emoji_id: '7890' },
  } }))
  await page.route(`**${base}/buttons/search/appearance`, route =>
    route.fulfill({ json: { success: true, data: { style: 'primary', emoji: '✅', icon_custom_emoji_id: null } } }))
  await page.route('**/api/admin/telegram/emoji/standard', route =>
    route.fulfill({ json: { success: true, data: { choices: ['✅', '✨'] } } }))
  await page.route(`**${base}/emoji/sets/video_pack`, route => route.fulfill({ json: {
    success: true, data: {
      name: 'video_pack', title: 'Video Pack', kind: 'custom_emoji',
      items: [{ id: 'video-item', emoji: '✨', custom_emoji_id: '9002', preview_available: true, format: 'webm' }],
    },
  } }))
  await page.route(`**${base}/emoji/sets/video_pack/previews/video-item?motion=true`, async route => route.fulfill({
    contentType: 'video/webm', body: await readFile(new URL('./assets/emoji-motion.webm', import.meta.url)),
  }))
  const { dialog } = await openAppearance(page, 'fa')
  await expect(page.locator('html')).toHaveAttribute('dir', 'rtl')
  await expect(dialog.getByRole('alert')).toContainText('دسترسی مدیریت')
  await expect(dialog.getByRole('button', { name: 'ذخیرهٔ پیام‌ها' })).toHaveCount(0)
  const current = dialog.getByRole('tab', { name: 'پیام‌ها' })
  await current.focus()
  await current.press('ArrowLeft')
  await expect(dialog.getByRole('tab', { name: 'دکمه‌ها' })).toHaveAttribute('aria-selected', 'true')
  await expect(dialog.getByText('این بات فعلاً از ایموجی عادی استفاده می‌کنه.')).toBeVisible()
  const saved = dialog.getByText('ظاهر ذخیره‌شده')
  await expect(saved).toBeVisible()
  await expect(saved.locator('..')).toContainText('✅')
  await dialog.getByRole('button', { name: 'انتخاب ایموجی' }).click()
  await expect(dialog.getByRole('button', { name: '✨' })).toBeVisible()
  await dialog.getByRole('button', { name: 'پک تلگرام', exact: true }).click()
  await dialog.getByLabel('نام پک ایموجی سفارشی').fill('video_pack')
  await dialog.getByRole('button', { name: 'باز کردن پک' }).click()
  const motion = dialog.locator('video[aria-label="پیش‌نمایش"]')
  await expect(motion).toBeInViewport()
  await expect.poll(() => motion.evaluate(element => (element as HTMLVideoElement).currentTime)).toBeGreaterThan(0.02)
  await expect(dialog.getByText(/این قابلیت باید برای بات فعال باشه/)).toBeVisible()
  await expect(dialog.getByRole('button', { name: 'انتخاب این ایموجی' })).toHaveCount(0)
  expect(await dialog.evaluate(element => element.scrollWidth - element.clientWidth)).toBeLessThanOrEqual(1)
})

test('requires a fresh read before retry and keeps the edit and newly added server content', async ({ page }) => {
  let changes = 0
  let stored: { texts: Record<string, string>; images: Record<string, string> } = { texts: { welcome: 'Original' }, images: {} }
  await page.route(`**${base}/content`, async route => {
    if (route.request().method() === 'PUT') {
      changes++
      stored = route.request().postDataJSON()
      if (changes === 1) {
        stored = { ...stored, texts: { ...stored.texts, legacy: 'Added on the server' } }
        await route.abort()
        return
      }
      expect(route.request().postDataJSON()).toEqual({
        texts: { welcome: 'Edited again', legacy: 'Added on the server' }, images: {},
      })
    }
    await route.fulfill({ json: { success: true, data: stored } })
  })
  const { dialog } = await openAppearance(page)
  const welcome = dialog.getByRole('textbox', { name: 'Welcome message', exact: true })
  const save = dialog.getByRole('button', { name: 'Save messages' })
  await welcome.fill('Edited')
  await save.click()
  await expect(dialog.getByRole('alert')).toContainText('Saving could not be confirmed')
  await expect(save).toBeDisabled()
  await welcome.fill('Edited again')
  await dialog.getByRole('button', { name: 'Refresh settings' }).click()
  await expect(save).toBeEnabled()
  await expect(welcome).toHaveText('Edited again')
  expect(changes).toBe(1)
  await save.click()
  await expect(dialog.getByRole('status')).toContainText('Messages saved')
  expect(changes).toBe(2)
})

test('searches the Unicode catalogue beyond the suggested emoji', async ({ page }) => {
  await page.route(`**${base}/content`, route => route.fulfill({ status: 404 }))
  await page.route(`**${base}`, route => route.fulfill({ json: { success: true, data: { ...bot, owner_premium: false } } }))
  await page.route(`**${base}/buttons/search`, route => route.fulfill({ status: 404 }))
  await page.route('**/api/admin/telegram/emoji/standard', route =>
    route.fulfill({ json: { success: true, data: { choices: ['✅'] } } }))
  const { dialog } = await openAppearance(page)
  await dialog.getByRole('tab', { name: 'Buttons' }).click()
  await dialog.getByRole('button', { name: 'Choose emoji' }).click()
  await expect(dialog.getByRole('button', { name: '✅' })).toBeVisible()
  await dialog.getByRole('combobox', { name: 'Emoji category' }).click()
  await page.getByRole('option', { name: 'Animals and nature' }).click()
  await dialog.getByLabel('Search emoji or English name').fill('otter')
  await dialog.getByRole('button', { name: '🦦' }).click()
  await expect(dialog.getByRole('button', { name: '🦦' })).toHaveAttribute('aria-pressed', 'true')
})

test('plays original TGS and WebM previews and restores saved motion', async ({ page }) => {
  const tgs = gzipSync(JSON.stringify({
    v: '5.7.4', fr: 60, ip: 0, op: 48, w: 512, h: 512, assets: [],
    layers: [{
      ty: 4, ind: 1, ip: 0, op: 48, st: 0, sr: 1,
      ks: {
        o: { a: 0, k: 100 }, r: { a: 0, k: 0 }, a: { a: 0, k: [0, 0, 0] },
        s: { a: 0, k: [100, 100, 100] },
        p: { a: 1, k: [
          { t: 0, s: [160, 256, 0], e: [350, 256, 0], i: { x: [0.7], y: [0.7] }, o: { x: [0.3], y: [0.3] } },
          { t: 47, s: [350, 256, 0] },
        ] },
      },
      shapes: [
        { ty: 'el', p: { a: 0, k: [0, 0] }, s: { a: 0, k: [160, 160] }, d: 1 },
        { ty: 'fl', c: { a: 0, k: [0.5, 0.2, 1, 1] }, o: { a: 0, k: 100 }, r: 1 },
      ],
    }],
  }))
  const webm = await readFile(new URL('./assets/emoji-motion.webm', import.meta.url))
  let saved = false
  let restored = 0
  const prefs = { key: 'search', bot_id: bot.id, style: 'primary', emoji: null, custom_emoji_id: '9002' }

  await page.route(`**${base}/content`, route => route.fulfill({ status: 404 }))
  await page.route(`**${base}`, route => route.fulfill({ json: { success: true, data: { ...bot, owner_premium: true } } }))
  await page.route(`**${base}/buttons/search`, route => {
    if (route.request().method() === 'PUT') {
      expect(route.request().postDataJSON()).toEqual({ style: 'primary', emoji: null, custom_emoji_id: '9002' })
      saved = true
    }
    return saved ? route.fulfill({ json: { success: true, data: prefs } }) : route.fulfill({ status: 404 })
  })
  await page.route(`**${base}/buttons/search/appearance`, route =>
    route.fulfill({ json: { success: true, data: { style: 'primary', emoji: null, icon_custom_emoji_id: '9002' } } }))
  await page.route(`**${base}/emoji/custom/9002/preview`, route => {
    restored++
    expect(route.request().headers().authorization).toBe('Bearer test-access')
    return route.fulfill({ contentType: 'video/webm', body: webm })
  })
  await page.route('**/api/admin/telegram/emoji/standard', route =>
    route.fulfill({ json: { success: true, data: { choices: ['✅'] } } }))
  await page.route(`**${base}/emoji/sets/animated_pack`, route => route.fulfill({ json: {
    success: true, data: {
      name: 'animated_pack', title: 'Animated Pack', kind: 'custom_emoji',
      items: [
        { id: 'vector-item', emoji: '☁️', custom_emoji_id: '9001', preview_available: true, format: 'tgs' },
        { id: 'video-item', emoji: '✨', custom_emoji_id: '9002', preview_available: true, format: 'webm' },
      ],
    },
  } }))
  for (const [id, contentType, body] of [
    ['vector-item', 'application/x-tgsticker', tgs], ['video-item', 'video/webm', webm],
  ] as const) {
    await page.route(`**${base}/emoji/sets/animated_pack/previews/${id}?motion=true`, route => {
      expect(route.request().headers().authorization).toBe('Bearer test-access')
      return route.fulfill({ contentType, body })
    })
  }

  const { dialog, trigger } = await openAppearance(page)
  await dialog.getByRole('tab', { name: 'Buttons' }).click()
  await dialog.getByRole('button', { name: 'Choose emoji' }).click()
  await dialog.getByRole('button', { name: 'Telegram pack', exact: true }).click()
  await dialog.getByLabel('Custom emoji set name').fill('animated_pack')
  await dialog.getByRole('button', { name: 'Open set' }).click()
  await expect(dialog.getByRole('button', { name: 'Preview ☁️ (1)' })).toHaveAttribute('aria-pressed', 'true')
  const vector = dialog.getByRole('img', { name: 'Preview' })
  await expect(vector).toHaveAttribute('aria-busy', 'false')
  const shape = vector.locator('svg')
  await expect(shape).toBeVisible()
  const initial = await shape.innerHTML()
  await expect.poll(() => shape.innerHTML()).not.toBe(initial)

  await dialog.getByRole('button', { name: 'Preview ✨ (2)' }).click()
  const video = dialog.locator('video[aria-label="Preview"]')
  await expect(video).toBeVisible()
  await expect.poll(() => video.evaluate(element => (element as HTMLVideoElement).currentTime)).toBeGreaterThan(0.02)
  await dialog.getByRole('button', { name: 'Use this emoji' }).click()
  const buttonPreview = dialog.locator('video[aria-label="Custom emoji"]')
  await expect(buttonPreview).toBeVisible()
  await dialog.getByRole('button', { name: 'Save button' }).click()
  await expect.poll(() => saved).toBe(true)
  await dialog.getByRole('button', { name: 'Close' }).click()
  await trigger.click()
  await dialog.getByRole('tab', { name: 'Buttons' }).click()
  await expect(buttonPreview).toBeVisible()
  await expect.poll(() => buttonPreview.evaluate(element => (element as HTMLVideoElement).currentTime)).toBeGreaterThan(0.02)
  expect(restored).toBe(1)
})

test('formats, previews and saves markdown independently for each message', async ({ page }) => {
  let stored = { texts: { help: '**literal help**', legacy: 'keep' } as Record<string, string>, images: {} }
  await page.route(`**${base}/content`, route => {
    if (route.request().method() === 'PUT') stored = route.request().postDataJSON()
    return route.fulfill({ json: { success: true, data: stored } })
  })
  const { dialog, trigger } = await openAppearance(page)
  const welcome = dialog.getByRole('textbox', { name: 'Welcome message', exact: true })
  const preview = dialog.getByRole('region', { name: 'Message preview' })
  await welcome.fill('سلام')
  await welcome.press('Control+a')
  await dialog.getByRole('button', { name: 'Bold', exact: true }).click()
  await expect(welcome).toHaveText('**سلام**')
  await expect(preview.locator('.message-prose strong')).toHaveText('سلام')
  await dialog.getByRole('button', { name: 'Undo', exact: true }).click()
  await expect(welcome).toHaveText('سلام')
  await dialog.getByRole('button', { name: 'Redo', exact: true }).click()
  await expect(welcome).toHaveText('**سلام**')
  const markdown = '**سلام**\n\n[Docs](https://example.com/)\n\n<img src=x> [bad](javascript:alert%281%29)\n\n![🦋](tg://emoji?id=5368324170671202286)\n\n| قابلیت | شرح |\n| --- | --- |\n| دانلود | فایل اصلی |'
  await welcome.fill(markdown)
  await expect(preview.getByRole('link', { name: 'Docs' })).toHaveAttribute('href', 'https://example.com/')
  await expect(preview.getByRole('link', { name: 'bad' })).toHaveCount(0)
  await expect(preview.locator('img')).toHaveCount(0)
  await expect(preview).toContainText('<img src=x>')
  await expect(preview).toContainText('🦋')
  await expect(preview.getByRole('cell', { name: 'فایل اصلی' })).toBeVisible()

  await dialog.getByRole('tab', { name: 'Help message', exact: true }).click()
  await expect(preview).toContainText('**literal help**')
  await dialog.getByRole('combobox', { name: 'Message format' }).click()
  await page.getByRole('option', { name: 'Markdown', exact: true }).click()
  await expect(preview.locator('.message-prose strong')).toHaveText('literal help')
  await dialog.getByRole('button', { name: 'Save messages' }).click()
  await expect(dialog.getByRole('status')).toContainText('Messages saved')
  expect(stored.texts).toEqual({
    legacy: 'keep', help_markdown: '**literal help**',
    welcome_markdown: markdown,
  })
  await dialog.getByRole('button', { name: 'Close' }).click()
  await trigger.click()
  await expect(preview.locator('.message-prose strong')).toHaveText('سلام')
})

test('edits a source table in one language without replacing the others', async ({ page }) => {
  const baseline = {
    sources_markdown: '## منابع',
    ru_sources_markdown: '## Источники',
    zh_sources_markdown: '## 来源',
  }
  let stored = { texts: baseline as Record<string, string>, images: {} }
  await page.route(`**${base}/content`, route => {
    if (route.request().method() === 'PUT') stored = route.request().postDataJSON()
    return route.fulfill({ json: { success: true, data: stored } })
  })
  const { dialog } = await openAppearance(page)
  await dialog.getByRole('tab', { name: 'Sources', exact: true }).click()
  const editor = dialog.getByRole('textbox', { name: 'Sources', exact: true })
  const language = dialog.getByRole('combobox', { name: 'Bot message language' })
  const preview = dialog.getByRole('region', { name: 'Message preview' })
  await expect(editor).toHaveText(baseline.sources_markdown)
  await language.click()
  await page.getByRole('option', { name: 'Русский' }).click()
  await expect(editor).toHaveText(baseline.ru_sources_markdown)
  const table = '## Источники\n\n| Источник | Возможности |\n| --- | --- |\n| YouTube | Поиск |'
  await editor.fill(table)
  await expect(preview.getByRole('cell', { name: 'Поиск' })).toBeVisible()
  await language.click()
  await page.getByRole('option', { name: '简体中文' }).click()
  await expect(editor).toHaveText(baseline.zh_sources_markdown)
  await dialog.getByRole('button', { name: 'Save messages' }).click()
  await expect(dialog.getByRole('status')).toContainText('Messages saved')
  expect(stored.texts).toEqual({ ...baseline, ru_sources_markdown: table })
})

test('keeps an unsaved draft when dismissing appearance by mistake', async ({ page }) => {
  let writes = 0
  await page.route(`**${base}/content`, route => {
    if (route.request().method() === 'PUT') writes++
    return route.fulfill({ json: { success: true, data: { texts: { welcome: 'Published' }, images: {} } } })
  })
  const { dialog, trigger } = await openAppearance(page)
  const editor = dialog.getByRole('textbox', { name: 'Welcome message', exact: true })
  const close = dialog.getByRole('button', { name: 'Close', exact: true })
  await expect(dialog.getByRole('button', { name: 'Save messages' })).toBeDisabled()
  await editor.fill('Draft')
  await close.click()
  await expect(dialog).toBeVisible()
  const keep = dialog.getByRole('button', { name: 'Keep editing' })
  await expect(keep).toBeFocused()
  await keep.click()
  await expect(editor).toHaveText('Draft')
  await expect(close).toBeFocused()
  await editor.press('Escape')
  await dialog.getByRole('button', { name: 'Discard changes' }).click()
  await expect(dialog).toBeHidden()
  await expect(trigger).toBeFocused()
  await trigger.click()
  await expect(editor).toHaveText('Published')
  expect(writes).toBe(0)
})

test('previews a selected file, uploads it on save and sends the returned private path', async ({ page }) => {
  const png = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aSMQAAAAASUVORK5CYII=', 'base64')
  const path = `/admin/telegram/bots/${bot.id}/content/images/1234`
  let uploads = 0
  let saves = 0
  let previews = 0
  let stored = { texts: { welcome: 'Welcome' }, images: {} }
  await page.route(`**${base}/content/images?*`, route => {
    uploads++
    expect(route.request().method()).toBe('POST')
    expect(route.request().headers().authorization).toBe('Bearer test-access')
    expect(route.request().postDataBuffer()).toEqual(png)
    const query = new URL(route.request().url()).searchParams
    expect(query.get('original_name')).toBe('welcome.png')
    expect(query.get('mime_type')).toBe('image/png')
    return route.fulfill({ status: 201, json: { success: true, data: { path } } })
  })
  await page.route(`**/api${path}`, route => {
    previews++
    expect(route.request().headers().authorization).toBe('Bearer test-access')
    return route.fulfill({ body: png, contentType: 'image/png' })
  })
  await page.route(`**${base}/content`, route => {
    if (route.request().method() === 'PUT') {
      saves++
      expect(uploads).toBe(1)
      stored = route.request().postDataJSON()
      expect(stored).toEqual({ texts: { welcome: 'Welcome' }, images: { welcome: path } })
    }
    return route.fulfill({ json: { success: true, data: stored } })
  })
  const { dialog, trigger } = await openAppearance(page)
  await expect(dialog.getByRole('button', { name: 'Choose image' })).toBeVisible()
  await expect(dialog.locator('input[type=url]')).toHaveCount(0)
  await dialog.getByLabel('Welcome image file').setInputFiles({ name: 'welcome.png', mimeType: 'image/png', buffer: png })
  const image = dialog.getByRole('region', { name: 'Message preview' }).locator('img')
  await expect(image).toHaveAttribute('src', /^blob:/)
  await expect(image).not.toHaveJSProperty('naturalWidth', 0)
  expect(uploads).toBe(0)
  await dialog.getByRole('button', { name: 'Save messages' }).click()
  await expect(dialog.getByRole('status')).toContainText('Messages saved')
  await dialog.getByRole('button', { name: 'Close' }).click()
  await trigger.click()
  await expect(image).toHaveAttribute('src', /^blob:/)
  expect(saves).toBe(1)
  expect(uploads).toBe(1)
  expect(previews).toBeGreaterThan(0)
})

test('shows a file picker without an HTTPS field in Persian', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 760 })
  await page.route(`**${base}/content`, route => route.fulfill({ status: 404 }))
  const { dialog } = await openAppearance(page, 'fa')
  const picker = dialog.getByRole('button', { name: 'انتخاب تصویر', exact: true })
  await expect(picker).toBeVisible()
  await expect(dialog.locator('input[type=url]')).toHaveCount(0)
  await expect(dialog.getByText(/لینک HTTPS/)).toHaveCount(0)
  const [chooser] = await Promise.all([page.waitForEvent('filechooser'), picker.click()])
  expect(chooser.isMultiple()).toBe(false)
})

test('updates the mini app settings and tracks an emoji pack without claiming immediate Telegram success', async ({ page }) => {
  let config = { name: 'Papilio Media', description: null, mini_app_url: null, delete_after_save: false }
  await page.route(`**${base}/content`, route => route.fulfill({ json: { success: true, data: { texts: {}, images: {} } } }))
  await page.route(`**${base}/settings`, route => {
    if (route.request().method() === 'PUT') {
      config = route.request().postDataJSON()
      expect(config).toEqual({
        name: 'Papilio Media', description: null, mini_app_url: 'https://mini.example.test/',
        delete_after_save: true, ph_delete_after_seconds: 30,
      })
    }
    return route.fulfill({ json: { success: true, data: config } })
  })
  await page.route(`**${base}/emoji/sets`, route => {
    const form = route.request().postData() ?? ''
    expect(form).toContain('name="file"')
    expect(form).toContain('testpack_by_papilio_media_bot')
    expect(form).toContain('custom_emoji')
    return route.fulfill({ status: 202, json: { success: true, data: { id: 765, name: 'testpack_by_papilio_media_bot', status: 'queued' } } })
  })
  await page.route(`**${base}/emoji/changes/765`, route => route.fulfill({
    json: { success: true, data: { id: 765, name: 'testpack_by_papilio_media_bot', status: 'applied' } },
  }))
  const { dialog } = await openAppearance(page)
  await dialog.getByRole('tab', { name: 'Profile and mini app' }).click()
  await dialog.getByLabel('Mini app HTTPS URL').fill('https://mini.example.test/')
  await dialog.getByRole('checkbox', { name: 'Delete file messages after the recipient confirms saving' }).check()
  const expiry = dialog.getByLabel('Auto-delete PH file messages (seconds)')
  await expiry.fill('0')
  await expect(dialog.getByRole('button', { name: 'Save settings' })).toBeDisabled()
  await expiry.fill('30')
  await dialog.getByRole('button', { name: 'Save settings' }).click()
  await expect(dialog.getByText('Settings saved.', { exact: true })).toBeVisible()
  await dialog.getByRole('tab', { name: 'Emoji packs' }).click()
  await dialog.getByLabel('Telegram pack name').fill('testpack_by_papilio_media_bot')
  await dialog.getByLabel('Pack title').fill('Admin pack')
  await dialog.getByLabel('Fallback emoji').fill('🙂')
  await dialog.getByLabel('PNG or WebP image').setInputFiles({ name: 'image.png', mimeType: 'image/png', buffer: Buffer.from([137, 80, 78, 71]) })
  await dialog.getByRole('button', { name: 'Submit request' }).click()
  await expect(dialog.getByText('Queued', { exact: false })).toBeVisible()
  await expect(dialog.getByText('Applied in Telegram', { exact: false })).toHaveCount(0)
  await dialog.getByRole('button', { name: 'Check status' }).click()
  await expect(dialog.getByText('Applied in Telegram', { exact: false })).toBeVisible()
})

test('preserves independent provider settings and protects a draft while switching buttons', async ({ page }) => {
  const saved = new Map<string, { style: string | null; emoji: string | null; custom_emoji_id: string | null }>([
    ['search_youtube', { style: 'danger', emoji: '🎞', custom_emoji_id: null }],
    ['search_soundcloud', { style: 'primary', emoji: '🎵', custom_emoji_id: null }],
    ['search_pinterest', { style: null, emoji: '📌', custom_emoji_id: null }],
  ])
  await page.route(`**${base}/content`, route => route.fulfill({ json: { success: true, data: { texts: {}, images: {} } } }))
  await page.route(`**${base}`, route => route.fulfill({ json: { success: true, data: { ...bot, owner_premium: false } } }))
  await page.route(new RegExp(base + '/buttons/[a-z_]+(?:/appearance)?$'), route => {
    const path = new URL(route.request().url()).pathname
    const key = path.split('/buttons/')[1]?.split('/')[0] ?? ''
    if (route.request().method() === 'PUT') saved.set(key, route.request().postDataJSON())
    const value = saved.get(key)
    if (!value) return route.fulfill({ status: 404, json: { success: false } })
    const data = path.endsWith('/appearance')
      ? { style: value.style, emoji: value.emoji, icon_custom_emoji_id: null }
      : { ...value, key, bot_id: bot.id }
    return route.fulfill({ json: { success: true, data } })
  })
  const { dialog } = await openAppearance(page)
  await dialog.getByRole('tab', { name: 'Buttons' }).click()
  await dialog.getByRole('combobox', { name: 'Button group' }).click()
  await page.getByRole('option', { name: 'Search', exact: true }).click()
  await expect(dialog.locator('.appearance-key')).toContainText('🎞 YouTube')
  await dialog.getByRole('combobox', { name: 'Button to edit' }).click()
  await page.getByRole('option', { name: 'SoundCloud', exact: true }).click()
  await expect(dialog.locator('.appearance-key')).toContainText('🎵 SoundCloud')
  await dialog.getByRole('combobox', { name: 'Button color' }).click()
  await page.getByRole('option', { name: 'Green', exact: true }).click()
  await expect(dialog.getByRole('combobox', { name: 'Button to edit' })).toBeDisabled()
  await dialog.getByRole('button', { name: 'Save button' }).click()
  await expect(dialog.locator('.appearance-key')).toHaveAttribute('data-color', 'success')
  await dialog.getByRole('combobox', { name: 'Button to edit' }).click()
  await page.getByRole('option', { name: 'Pinterest' }).click()
  await expect(dialog.locator('.appearance-key')).toContainText('📌 Pinterest')
  expect(saved.get('search_soundcloud')?.style).toBe('success')
  expect(saved.get('search_youtube')?.style).toBe('danger')
})

test('saves screen copy, a custom button label and only the selected screen image', async ({ page }) => {
  let writes = 0
  const png = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aSM0AAAAASUVORK5CYII=', 'base64')
  const initial = {
    texts: { welcome: 'Welcome', help: 'Help', unrelated: 'Keep this' },
    images: { welcome: 'https://assets.example.test/start.png' },
  }
  await page.route('https://assets.example.test/**', route => route.fulfill({ status: 404 }))
  await page.route(`**${base}/content`, route => {
    if (route.request().method() === 'PUT') {
      writes++
      const input = route.request().postDataJSON()
      expect(input).toEqual({
        texts: { ...initial.texts, search_menu: 'Choose your catalogue', button_search_youtube: 'Video finder' },
        images: { ...initial.images, search_youtube: `/admin/telegram/bots/${bot.id}/content/images/582` },
      })
      return route.fulfill({ json: { success: true, data: input } })
    }
    return route.fulfill({ json: { success: true, data: initial } })
  })
  await page.route(`**${base}/content/images?*`, route => route.fulfill({ status: 201,
    json: { success: true, data: { path: `/admin/telegram/bots/${bot.id}/content/images/582` } },
  }))
  await page.route(`**${base}/content/images/582`, route => route.fulfill({ contentType: 'image/png', body: png }))
  const { dialog } = await openAppearance(page)
  await dialog.getByRole('tab', { name: 'Other text and images' }).click()
  await dialog.getByLabel('Custom text').fill('Choose your catalogue')
  await dialog.getByRole('combobox', { name: 'Text to edit' }).click()
  await page.getByRole('option', { name: 'Button · YouTube', exact: true }).click()
  await dialog.getByLabel('Custom text').fill('Video finder')
  await dialog.getByRole('combobox', { name: 'Screen image' }).click()
  await page.getByRole('option', { name: 'YouTube search', exact: true }).click()
  await dialog.locator('input[type=file]').setInputFiles({ name: 'source.png', mimeType: 'image/png', buffer: png })
  await dialog.getByRole('button', { name: 'Save messages' }).click()
  await expect.poll(() => writes).toBe(1)
  await expect(dialog.getByRole('status')).toHaveText('Messages saved.')
  await dialog.getByRole('combobox', { name: 'Text to edit' }).click()
  await page.getByRole('option', { name: 'Search menu text', exact: true }).click()
  await expect(dialog.getByLabel('Custom text')).toHaveValue('Choose your catalogue')
})
