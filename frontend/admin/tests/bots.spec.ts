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
  await page.goto('/#/bots')
  await page.getByLabel('Mobile number').fill('09121234567')
  await page.getByLabel('Password', { exact: true }).fill('sample-password')
  await page.getByRole('button', { name: 'Sign in to panel' }).click()
}

test('saves the shared Bot API credentials and clears the hash field', async ({ page }) => {
  let apiId: number | null = null
  const apiHash = 'a'.repeat(32)
  await page.route('**/api/admin/telegram/bots?*', (route) =>
    route.fulfill({ json: {
      success: true, data: [],
      meta: { pager: { total_items: 0, total_pages: 0, has_prev: false, has_next: false }, filters: [] },
    } }))
  await page.route('**/api/admin/telegram/bot-api', (route) => {
    if (route.request().method() === 'PUT') {
      expect(route.request().postDataJSON()).toEqual({ api_id: 123, api_hash: apiHash })
      apiId = 123
    }
    return route.fulfill({ json: { success: true, data: { api_id: apiId } } })
  })
  await signIn(page)
  const trigger = page.getByRole('button', { name: 'Bot API', exact: true })
  await trigger.click()
  const dialog = page.getByRole('dialog', { name: 'Bot API' })
  await dialog.getByLabel('API ID').fill('123')
  const hash = dialog.getByLabel('API Hash')
  await hash.fill(apiHash)
  await dialog.getByRole('button', { name: 'Save credentials' }).click()
  await expect(dialog.getByRole('status')).toHaveText('Credentials saved.')
  await expect(hash).toHaveValue('')
  await dialog.getByRole('button', { name: 'Close', exact: true }).last().click()
  await trigger.click()
  await expect(dialog.getByLabel('API ID')).toHaveValue('123')
  await expect(hash).toHaveValue('')
})

test('keeps the close control square and returns focus to the register button', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await page.route('**/api/admin/telegram/bots?*', (route) =>
    route.fulfill({ json: {
      success: true, data: [],
      meta: { pager: { total_items: 0, total_pages: 0, has_prev: false, has_next: false }, filters: [] },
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
  let allowConfirmation = false
  await page.route(/\/api\/admin\/telegram\/bots(?:\?.*)?$/, async (route) => {
    expect(route.request().headers().authorization).toBe('Bearer test-access')
    if (route.request().method() === 'GET') {
      await route.fulfill({ json: {
        success: true,
        data: registered ? [storedBot] : [],
        meta: { pager: { total_items: Number(registered), total_pages: Number(registered), has_prev: false, has_next: false }, filters: [] },
      } })
      return
    }
    submissions++
    const token = submissions === 1 ? '123456701:invalid' : '123456701:test-token'
    expect(route.request().postDataJSON()).toEqual({ token })
    await route.fulfill({ status: 202, json: {
      success: true, data: { id: submissions, status: 'queued', bot_id: null, error_code: null },
    } })
  })
  await page.route('**/api/admin/telegram/bots/registrations/1', (route) =>
    route.fulfill({ json: { success: true, data: {
      id: 1, status: 'failed', bot_id: null, error_code: 'telegram_bot_rejected',
    } } }))
  await page.route('**/api/admin/telegram/bots/registrations/2', (route) => {
    registered = allowConfirmation
    return route.fulfill({ json: { success: true, data: {
      id: 2, status: registered ? 'confirmed' : 'queued',
      bot_id: registered ? storedBot.id : null, error_code: null,
    } } })
  })
  await page.route(`**/api/admin/telegram/bots/${storedBot.id}`, (route) =>
    route.fulfill({ json: { success: true, data: storedBot } }))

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
  await expect(token).toHaveValue('')
  await token.fill('123456701:test-token')
  await dialog.getByRole('button', { name: 'Register bot' }).click()
  await expect(dialog.getByRole('status')).toHaveText('Waiting for Telegram verification…')
  await expect(page.getByText('No bots registered yet')).toBeVisible()
  expect(submissions).toBe(2)
  allowConfirmation = true
  await expect(dialog).toBeHidden()
  const bot = page.getByRole('row', { name: /Papilio Media/ })
  await expect(bot.getByText('@papilio_media_bot')).toBeVisible()
  await expect(bot.getByText('Connected', { exact: true })).toBeVisible()
  await expect(page.getByRole('status').filter({ hasText: 'Papilio Media' })).toBeVisible()
  expect(await page.evaluate(() => JSON.stringify([localStorage, sessionStorage]))).not.toContain('test-token')
})

test('checks an accepted registration again without another submission', async ({ page }) => {
  let submissions = 0
  let checks = 0
  let registered = false
  await page.route(/\/api\/admin\/telegram\/bots(?:\?.*)?$/, async (route) => {
    if (route.request().method() === 'POST') {
      submissions++
      await route.fulfill({ status: 202, json: {
        success: true, data: { id: 128, status: 'queued', bot_id: null, error_code: null },
      } })
    } else {
      await route.fulfill({ json: {
        success: true, data: registered ? [storedBot] : [],
        meta: { pager: { total_items: Number(registered), total_pages: Number(registered), has_prev: false, has_next: false }, filters: [] },
      } })
    }
  })
  await page.route('**/api/admin/telegram/bots/registrations/128', (route) => {
    checks++
    if (checks === 1) return route.fulfill({ status: 503 })
    registered = true
    return route.fulfill({ json: { success: true, data: {
      id: 128, status: 'confirmed', bot_id: storedBot.id, error_code: null,
    } } })
  })
  await page.route(`**/api/admin/telegram/bots/${storedBot.id}`, (route) =>
    route.fulfill({ json: { success: true, data: storedBot } }))

  await signIn(page)
  await page.getByRole('button', { name: 'Register first bot' }).click()
  const dialog = page.getByRole('dialog', { name: 'Register a bot' })
  const token = dialog.getByLabel('Bot token')
  await token.fill('123456701:test-token')
  await dialog.getByRole('button', { name: 'Register bot' }).click()
  await expect(dialog.getByRole('alert')).toHaveText('Could not load the registration status. Check it again.')
  await expect(token).toHaveValue('')
  await dialog.getByRole('button', { name: 'Close' }).click()
  await page.getByRole('button', { name: 'Registration status' }).click()
  await dialog.getByRole('button', { name: 'Check status' }).click()
  await expect(page.getByRole('row', { name: /Papilio Media/ })).toBeVisible()
  expect(submissions).toBe(1)
  expect(checks).toBe(2)
})

test('uses server pagination and nullable status without treating missing permission as an empty list', async ({ page }) => {
  let connected: boolean | null = null
  await page.route('**/api/admin/telegram/bots?*', async (route) => {
    const params = new URL(route.request().url()).searchParams
    expect(params.get('per_page')).toBe('20')
    if (params.get('page') === '2') {
      await route.fulfill({ status: 403, json: { success: false } })
    } else {
      await route.fulfill({ json: {
        success: true,
        data: [{ ...storedBot, connected }],
        meta: { pager: { total_items: 21, total_pages: 2, has_prev: false, has_next: true }, filters: [] },
      } })
    }
  })
  await signIn(page)
  const row = page.getByRole('row', { name: /Papilio Media/ })
  await expect(row.getByText('Unknown')).toBeVisible()
  connected = true
  await page.getByRole('button', { name: 'Refresh list' }).click()
  await expect(row.getByText('Connected')).toBeVisible()
  await expect(page.getByText('Page 1 of 2')).toBeVisible()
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
      meta: { pager: { total_items: Number(registered), total_pages: Number(registered), has_prev: false, has_next: false }, filters: [] },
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

const noWebhook = {
  registered: false,
  host: null,
  pending_updates: 0,
  allowed_updates: null,
  max_connections: null,
  last_error_at: null,
}
const registeredWebhook = {
  registered: true,
  host: 'edge.example.test',
  pending_updates: 3,
  allowed_updates: ['message', 'callback_query'],
  max_connections: 40,
  last_error_at: null,
}

async function showWebhook(page: Page) {
  await page.route('**/api/admin/telegram/bots?*', (route) =>
    route.fulfill({ json: {
      success: true, data: [storedBot],
      meta: { pager: { total_items: 1, total_pages: 1, has_prev: false, has_next: false }, filters: [] },
    } }))
  await signIn(page)
  const trigger = page.getByRole('row', { name: /Papilio Media/ }).getByRole('button', { name: /Webhook/ })
  await expect(trigger).toBeVisible({ timeout: 5_000 })
  await trigger.click()
  const dialog = page.getByRole('dialog', { name: 'Manage webhook' })
  await expect(dialog).toBeVisible()
  return { dialog, trigger }
}

test('registers the selected bot’s managed webhook and reads back its actual status', async ({ page }) => {
  let registered = false
  let allowConfirmation = false
  let changes = 0
  const path = `/api/admin/telegram/bots/${storedBot.id}/webhook`
  await page.route(url => url.pathname === path || url.pathname === path + '/inbox', async (route) => {
    const request = route.request()
    expect(request.headers().authorization).toBe('Bearer test-access')
    if (request.method() === 'PUT') {
      expect(new URL(request.url()).pathname).toBe(path + '/inbox')
      expect(request.postDataJSON()).toEqual({ base_url: 'https://edge.example.test/bot' })
      changes++
      await route.fulfill({ status: 202, json: { success: true, data: { id: 71, status: 'queued' } } })
    } else {
      expect(request.method()).toBe('GET')
      expect(new URL(request.url()).pathname).toBe(path)
      await route.fulfill({ json: { success: true, data: registered ? registeredWebhook : noWebhook } })
    }
  })
  await page.route(`**${path}/changes/71`, (route) => {
    registered = allowConfirmation
    return route.fulfill({ json: {
      success: true, data: { id: 71, status: registered ? 'applied' : 'running' },
    } })
  })
  const { dialog, trigger } = await showWebhook(page)
  await expect(dialog.getByText('Not registered', { exact: true })).toBeVisible()
  const address = dialog.getByLabel('HTTPS base URL', { exact: true })
  await address.fill('https://edge.example.test/bot?key=private')
  await dialog.getByRole('button', { name: 'Register webhook', exact: true }).click()
  await expect(address).toHaveAttribute('aria-invalid', 'true')
  expect(changes).toBe(0)

  await address.fill('https://edge.example.test/bot')
  await dialog.getByRole('button', { name: 'Register webhook', exact: true }).click()
  await expect(dialog.getByText('Waiting for Telegram to apply the change…')).toBeVisible()
  await expect(dialog.getByText('Telegram accepted the webhook registration.')).toHaveCount(0)
  allowConfirmation = true
  await expect(dialog.getByText('edge.example.test', { exact: true })).toBeVisible()
  await expect(dialog.getByText('Registered', { exact: true })).toBeVisible()
  await expect(dialog.getByText('3', { exact: true })).toBeVisible()
  expect(changes).toBe(1)
  await dialog.getByRole('button', { name: 'Close' }).click()
  await expect(trigger).toBeFocused()
})

test('requires confirmation for deletion and displays pending updates without a webhook', async ({ page }) => {
  let removals = 0
  await page.route(`**/api/admin/telegram/bots/${storedBot.id}/webhook`, async (route) => {
    if (route.request().method() === 'DELETE') {
      expect(route.request().postData()).toBeNull()
      removals++
      await route.fulfill({ status: 202, json: { success: true, data: { id: 72, status: 'queued' } } })
    } else {
      await route.fulfill({ json: {
        success: true,
        data: removals ? { ...noWebhook, pending_updates: 3 } : registeredWebhook,
      } })
    }
  })
  await page.route(`**/api/admin/telegram/bots/${storedBot.id}/webhook/changes/72`, (route) =>
    route.fulfill({ json: { success: true, data: { id: 72, status: 'applied' } } }))
  const { dialog } = await showWebhook(page)
  await expect(dialog.getByLabel('HTTPS base URL', { exact: true })).toHaveCount(0)
  await dialog.getByRole('button', { name: 'Change destination' }).click()
  await expect(dialog.getByLabel('HTTPS base URL', { exact: true })).toBeFocused()
  await dialog.getByRole('button', { name: 'Cancel', exact: true }).click()
  const remove = dialog.getByRole('button', { name: 'Remove webhook', exact: true })
  await expect(dialog.getByRole('button', { name: 'Change destination' })).toBeFocused()
  expect((await remove.boundingBox())?.height).toBeLessThanOrEqual(36)
  await remove.click()
  expect(removals).toBe(0)
  await expect(dialog.getByText('Pending updates are kept.', { exact: false })).toBeVisible()
  await dialog.getByRole('button', { name: 'Confirm removal' }).click()
  await expect(dialog.getByText('Not registered', { exact: true })).toBeVisible()
  await expect(dialog.getByText('3', { exact: true })).toBeVisible()
  expect(removals).toBe(1)
})

test('does not repeat an unconfirmed edit and reads status before allowing another', async ({ page }) => {
  let changes = 0
  const path = `/api/admin/telegram/bots/${storedBot.id}/webhook`
  await page.route(url => url.pathname === path || url.pathname === path + '/inbox', async (route) => {
    if (route.request().method() === 'PUT') {
      changes++
      await route.fulfill({ status: 202, json: { success: true, data: { id: 73, status: 'queued' } } })
    } else {
      await route.fulfill({ json: { success: true, data: changes ? registeredWebhook : noWebhook } })
    }
  })
  await page.route(`**${path}/changes/73`, (route) =>
    route.fulfill({ json: { success: true, data: { id: 73, status: 'unconfirmed' } } }))
  const { dialog } = await showWebhook(page)
  await expect(dialog.getByText('Not registered', { exact: true })).toBeVisible()
  await dialog.getByLabel('HTTPS base URL', { exact: true }).fill('https://edge.example.test')
  await dialog.getByRole('button', { name: 'Register webhook', exact: true }).click()
  await expect(dialog.getByRole('alert')).toContainText('The change could not be confirmed')
  await expect(dialog.getByRole('button', { name: 'Register webhook', exact: true })).toHaveCount(0)
  await dialog.getByRole('button', { name: 'Refresh status' }).click()
  await expect(dialog.getByText('Registered', { exact: true })).toBeVisible()
  expect(changes).toBe(1)
  const edit = dialog.getByRole('button', { name: 'Change destination' })
  await edit.click()
  await dialog.getByLabel('HTTPS base URL', { exact: true }).fill('https://other.example.test')
  await dialog.getByRole('button', { name: 'Replace webhook' }).click()
  await expect(dialog.getByRole('alert')).toContainText('The change could not be confirmed')
  await dialog.getByRole('button', { name: 'Refresh status' }).click()
  await expect(edit).toBeVisible()
  expect(changes).toBe(2)
})

test('keeps an accepted change separate from a failed status refresh', async ({ page }) => {
  let changed = false
  let canRead = true
  const path = `/api/admin/telegram/bots/${storedBot.id}/webhook`
  await page.route(url => url.pathname === path || url.pathname === path + '/inbox', async (route) => {
    if (route.request().method() === 'PUT') {
      expect(changed).toBe(false)
      changed = true
      canRead = false
      await route.fulfill({ status: 202, json: { success: true, data: { id: 74, status: 'queued' } } })
    } else if (canRead) {
      await route.fulfill({ json: { success: true, data: changed ? registeredWebhook : noWebhook } })
    } else {
      await route.fulfill({ status: 502, json: { success: false } })
    }
  })
  await page.route(`**${path}/changes/74`, (route) =>
    route.fulfill({ json: { success: true, data: { id: 74, status: 'applied' } } }))
  const { dialog } = await showWebhook(page)
  await dialog.getByLabel('HTTPS base URL', { exact: true }).fill('https://edge.example.test')
  await dialog.getByRole('button', { name: 'Register webhook', exact: true }).click()
  await expect(dialog.getByRole('status').filter({ hasText: 'Telegram accepted' }))
    .toHaveText('Telegram accepted the webhook registration.')
  await expect(dialog.getByRole('alert')).toHaveText('The current webhook status could not be read.')
  await expect(dialog.getByRole('button', { name: 'Register webhook', exact: true })).toHaveCount(0)
  canRead = true
  await dialog.getByRole('button', { name: 'Refresh status' }).click()
  await expect(dialog.getByText('Registered', { exact: true })).toBeVisible()
})

test('resumes an accepted webhook change after closing and reopening its dialog', async ({ page }) => {
  let submissions = 0
  let applied = false
  const base = `/api/admin/telegram/bots/${storedBot.id}/webhook`
  await page.route(url => url.pathname.startsWith(base), async route => {
    const path = new URL(route.request().url()).pathname
    if (route.request().method() === 'PUT') {
      submissions++
      await route.fulfill({ status: 202, json: { success: true, data: { id: 88, status: 'queued' } } })
    } else if (path.endsWith('/changes/88')) {
      await route.fulfill({ json: { success: true, data: { id: 88, status: applied ? 'applied' : 'running' } } })
    } else {
      await route.fulfill({ json: { success: true, data: applied ? registeredWebhook : noWebhook } })
    }
  })
  const { dialog, trigger } = await showWebhook(page)
  await dialog.getByLabel('HTTPS base URL', { exact: true }).fill('https://edge.example.test')
  await dialog.getByRole('button', { name: 'Register webhook', exact: true }).click()
  await expect(dialog.getByText('Waiting for Telegram to apply the change…')).toBeVisible()
  await dialog.getByRole('button', { name: 'Close' }).click()
  await expect(dialog).toBeHidden()
  await trigger.click()
  await expect(dialog.getByText('Waiting for Telegram to apply the change…')).toBeVisible()
  expect(submissions).toBe(1)
  applied = true
  await expect(dialog.getByText('Telegram accepted the webhook registration.')).toBeVisible()
})

test('queues an external webhook on its own route without displaying its secret', async ({ page }) => {
  let accepted = false
  const path = `/api/admin/telegram/bots/${storedBot.id}/webhook`
  await page.route('**' + path, route => {
    if (route.request().method() === 'PUT') {
      expect(route.request().postDataJSON()).toEqual({
        url: 'https://external.example.test/events', secret_token: 'shared-test-secret', allowed_updates: ['message', 'callback_query'],
      })
      accepted = true
      return route.fulfill({ status: 202, json: { success: true, data: { id: 373, status: 'queued' } } })
    }
    return route.fulfill({ json: { success: true, data: accepted ? registeredWebhook : noWebhook } })
  })
  await page.route('**' + path + '/changes/373', route => route.fulfill({ json: { success: true, data: { id: 373, status: 'applied' } } }))
  const { dialog } = await showWebhook(page)
  await dialog.getByRole('checkbox', { name: 'External destination' }).check()
  await dialog.getByLabel('Full webhook URL').fill('https://external.example.test/events')
  const key = dialog.getByLabel('Webhook shared secret')
  await expect(key).toHaveAttribute('type', 'password')
  await key.fill('shared-test-secret')
  await dialog.getByRole('button', { name: 'Register webhook', exact: true }).click()
  await expect(dialog.getByText('Registered', { exact: true })).toBeVisible()
  expect(accepted).toBe(true)
  await expect(dialog).not.toContainText('shared-test-secret')
})

test('sends the optional owner ID with a bot registration for Premium observation', async ({ page }) => {
  let registered = false
  await page.route('**/api/admin/telegram/bots?*', route => route.fulfill({
    json: { success: true, data: [], meta: { pager: { total_items: 0, total_pages: 0, has_prev: false, has_next: false }, filters: [] } },
  }))
  await page.route('**/api/admin/telegram/bots', route => {
    expect(route.request().postDataJSON()).toEqual({ token: '123456701:test-token', owner_telegram_id: 413215621 })
    registered = true
    return route.fulfill({ status: 202, json: { success: true, data: { id: 815, status: 'queued' } } })
  })
  await page.route('**/api/admin/telegram/bots/registrations/815', route => route.fulfill({
    json: { success: true, data: { id: 815, status: 'queued' } },
  }))
  await signIn(page)
  await page.getByRole('button', { name: 'Register first bot' }).click()
  const dialog = page.getByRole('dialog', { name: 'Register a bot' })
  await dialog.getByLabel('Bot token').fill('123456701:test-token')
  const owner = dialog.getByLabel('Bot owner Telegram ID (optional)', { exact: true })
  await owner.fill('invalid')
  await dialog.getByRole('button', { name: 'Register bot', exact: true }).click()
  await expect(owner).toHaveAttribute('aria-invalid', 'true')
  expect(registered).toBe(false)
  await owner.fill('۴۱۳۲۱۵۶۲۱')
  await dialog.getByRole('button', { name: 'Register bot', exact: true }).click()
  await expect.poll(() => registered).toBe(true)
})
