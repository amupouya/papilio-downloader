import { expect, test } from '@playwright/test'
import type { Page } from '@playwright/test'

const success = (data: unknown, meta?: unknown) => ({ success: true, data, meta })
const paged = (data: unknown, pager: unknown) => success(data, { pager, filters: [] })
const pager = { total_items: 1, total_pages: 1, has_prev: false, has_next: false }
const timestamp = '2026-11-28T08:00:00Z'

async function signIn(page: Page, path: string, locale = 'en') {
  await page.addInitScript(value => localStorage.setItem('papilio-downloader.admin.locale', value), locale)
  await page.route('**/api/admin/auth/tokens', route => route.fulfill({ json: success({ access_token: 'test-access', refresh_token: 'test-refresh' }) }))
  await page.goto(path)
  await page.locator('input[type=tel]').fill('09121234567')
  await page.locator('input[type=password]').fill('sample-password')
  await page.locator('form button[type=submit]').click()
}

test('filters real audit fields through the owner route and copies a raw identifier', async ({ page }) => {
  await page.context().grantPermissions(['clipboard-read', 'clipboard-write'])
  await page.route('**/api/admin/account/me', route => route.fulfill({ json: success({ first_name: 'Test', last_name: 'Operator', mobile: '09121234567' }) }))
  let filtered = false
  const events = success([
    { id: 401, actor_id: 851214621, action: 'user.role.update', target_id: '805267321', created_at: timestamp },
  ], { pager, filters: [{ key: 'action', type: 'checkbox', options: [{ id: 'user.role.update', label: 'Account role changed', count: 1 }] }], sorts: {} })
  await page.route('**/api/admin/audit?*', route => {
    expect(route.request().headers().authorization).toBe('Bearer test-access')
    return route.fulfill({ json: events })
  })
  await page.route('**/api/admin/users/851214621/audit?*', route => {
    const query = new URL(route.request().url()).searchParams
    expect(route.request().headers().authorization).toBe('Bearer test-access')
    expect(query.has('actor_id')).toBe(false)
    expect(query.getAll('action')).toEqual(['user.role.update'])
    filtered = true
    return route.fulfill({ json: events })
  })
  await signIn(page, '/#/audit')
  await expect(page.getByRole('cell', { name: /805267321/ })).toBeVisible()
  await page.getByLabel('Actor ID').fill('۸۵۱۲۱۴۶۲۱')
  await page.getByRole('combobox', { name: 'Action' }).click()
  await page.getByRole('option', { name: 'Account role changed' }).click()
  await page.getByRole('button', { name: 'Apply filters' }).click()
  await expect.poll(() => filtered).toBe(true)
  await page.getByRole('cell', { name: /805267321/ }).getByRole('button').click()
  await expect.poll(() => page.evaluate(() => navigator.clipboard.readText())).toBe('805267321')
})

test('stores raw file bytes and downloads the same attachment by ID', async ({ page }) => {
  const stored = { id: 531, content_id: 691, original_name: 'report.txt', mime_type: 'text/plain', created_at: timestamp }
  await page.route('**/api/admin/account/me', route => route.fulfill({ json: success({ first_name: 'Test', last_name: 'Operator', mobile: '09121234567' }) }))
  await page.route('**/api/admin/storage/files?*', route => {
    if (route.request().method() === 'POST') {
      const query = new URL(route.request().url()).searchParams
      expect(query.get('original_name')).toBe('report.txt')
      expect(query.get('mime_type')).toBe('text/plain')
      expect(route.request().postData()).toBe('Stored report')
      return route.fulfill({ status: 201, json: success(stored) })
    }
    return route.fulfill({ json: paged([], { ...pager, total_items: 0, total_pages: 0 }) })
  })
  await page.route('**/api/admin/storage/files/531', route => route.fulfill({ json: success(stored) }))
  await page.route('**/api/admin/storage/files/531/content', route => {
    expect(route.request().headers().authorization).toBe('Bearer test-access')
    return route.fulfill({ body: 'Stored report', contentType: 'text/plain' })
  })
  await page.route('**/api/admin/storage/config', route => route.fulfill({ json: success({ id: 108, backend: 'local' }) }))
  await signIn(page, '/#/storage')
  await page.getByLabel('Choose a file').setInputFiles({ name: 'report.txt', mimeType: 'text/plain', buffer: Buffer.from('Stored report') })
  await page.getByRole('button', { name: 'Upload file' }).click()
  await expect(page.getByText('File stored.', { exact: true })).toBeVisible()
  const downloading = page.waitForEvent('download')
  await page.getByRole('row', { name: /report.txt/ }).getByRole('button', { name: 'Download', exact: true }).click()
  expect((await downloading).suggestedFilename()).toBe('report.txt')
})

test('classifies a link without queueing it and follows the selected source cursor', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 820 })
  await page.route('**/api/admin/account/me', route => route.fulfill({ json: success({ first_name: 'Test', last_name: 'Operator', mobile: '09121234567' }) }))
  await page.route('**/api/admin/downloader/credentials/youtube', route => route.fulfill({ status: 403, json: { success: false } }))
  await page.route('**/api/admin/downloader/jobs*', () => { throw Error('Inspection must not submit any job') })
  await page.route('**/api/admin/downloader/links/inspections', route => {
    expect(route.request().postDataJSON()).toEqual({ url: 'https://youtu.be/dQw4w9WgXcQ' })
    return route.fulfill({ json: success({ channel: 'youtube', operation: 'youtube.video', identity: 'dQw4w9WgXcQ', owner: null, member_id: null, short_variant: null }) })
  })
  const preview = 'https://i.ytimg.com/vi/watchone/default.jpg'
  await page.route(preview, route => route.fulfill({ status: 204 }))
  await page.route('**/api/admin/channels/youtube/search?*', route => route.fulfill({ json: success([{ video_id: 'watchone', title: 'First result', thumbnail_url: preview }], { next_cursor: 'source-cursor' }) }))
  await page.route('**/api/admin/channels/youtube/search/continuation?*', route => {
    expect(new URL(route.request().url()).searchParams.get('cursor')).toBe('source-cursor')
    return route.fulfill({ json: success([{ video_id: 'watchtwo', title: 'Second result' }], { next_cursor: null }) })
  })
  await signIn(page, '/#/tools')
  await page.getByLabel('One link', { exact: true }).fill('https://youtu.be/dQw4w9WgXcQ')
  await page.getByRole('button', { name: 'Inspect', exact: true }).click()
  await expect(page.getByText('dQw4w9WgXcQ', { exact: true })).toBeVisible()
  await page.getByLabel('Search phrase').fill('papilio')
  await page.getByRole('button', { name: 'Search', exact: true }).click()
  await page.getByRole('button', { name: 'More results' }).click()
  await expect(page.getByText('First result')).toBeVisible()
  await expect(page.locator('img.catalog-thumbnail')).toHaveAttribute('src', preview)
  await expect(page.getByText('Second result')).toBeVisible()
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(360)
})

test('saves the self profile and requires confirmation before closing sessions', async ({ page }) => {
  let name = 'Test'
  let closed = false
  await page.route('**/api/admin/account/me', route => {
    if (route.request().method() === 'PATCH') {
      expect(route.request().postDataJSON()).toEqual({ first_name: 'Updated', last_name: 'Operator' })
      name = 'Updated'
    }
    return route.fulfill({ json: success({ first_name: name, last_name: 'Operator', mobile: '09121234567' }) })
  })
  await page.route('**/api/admin/account/me/sessions?*', route => route.fulfill({ json: paged([
    { id: 'dc3d5ea4-500d-4ec3-af6a-0cc93add186c', current: true, user_agent: 'Current browser', last_seen_at: timestamp, expires_at: timestamp },
    ...(closed ? [] : [{ id: 'dc3d5ea4-500d-4ec3-af6a-0cc93add186d', current: false, user_agent: 'Other browser', last_seen_at: timestamp, expires_at: timestamp }]),
  ], { ...pager, total_items: closed ? 1 : 2 }) }))
  await page.route('**/api/admin/account/me/sessions', route => {
    expect(route.request().method()).toBe('DELETE')
    closed = true
    return route.fulfill({ json: success({ count: 1 }) })
  })
  await signIn(page, '/#/account')
  await page.getByLabel('First name').fill('Updated')
  await page.getByRole('button', { name: 'Save name' }).click()
  await expect(page.getByText('Updated Operator', { exact: true })).toBeVisible()
  await page.getByRole('button', { name: 'Close other sessions' }).click()
  expect(closed).toBe(false)
  await page.getByRole('button', { name: 'Confirm closure' }).click()
  await expect(page.getByText('Session access closed.')).toBeVisible()
  await expect(page.getByText('Other browser')).toHaveCount(0)
})

test('changes a role assignment with the existing permission mask contract', async ({ page }) => {
  let mask = 1
  const role = { id: 123, key: 'support', title: 'Support operators', description: null, is_active: true }
  await page.route('**/api/admin/account/me', route => route.fulfill({ json: success({ first_name: 'Test', last_name: 'Operator', mobile: '09121234567' }) }))
  await page.route('**/api/admin/users?*', route => route.fulfill({ json: paged([], { ...pager, total_items: 0 }) }))
  await page.route('**/api/admin/roles?*', route => route.fulfill({ json: paged([role], pager) }))
  await page.route('**/api/admin/roles/123/scopes?*', route => route.fulfill({ json: paged([{ scope_id: 345, permissions: mask }], pager) }))
  await page.route('**/api/admin/roles/123/scopes', route => {
    expect(route.request().method()).toBe('PATCH')
    expect(route.request().postDataJSON()).toEqual({ scope_id: 345, permissions: 5 })
    mask = 5
    return route.fulfill({ json: success({ scope_id: 345, permissions: mask }) })
  })
  await signIn(page, '/#/access')
  await page.getByRole('button', { name: 'Roles', exact: true }).click()
  await page.getByRole('row', { name: /Support operators/ }).getByRole('button', { name: 'Permissions', exact: true }).click()
  const permissions = page.getByRole('region', { name: /Permissions.*Support operators/ })
  await permissions.getByRole('button', { name: 'Edit permissions' }).click()
  await expect(permissions.getByRole('checkbox', { name: 'Read' })).toBeChecked()
  await permissions.getByRole('checkbox', { name: 'Update' }).check()
  await permissions.getByRole('button', { name: 'Save', exact: true }).click()
  await expect(permissions.getByRole('row', { name: /345/ })).toContainText('Update')
})

test('reads credential flags and activates an S3 connection only after confirmation', async ({ page }) => {
  let active = false
  const provider = () => ({ id: 914, key: 'backups', title: 'Backup bucket', description: null, is_active: active })
  await page.route('**/api/admin/account/me', route => route.fulfill({ json: success({ first_name: 'Test', last_name: 'Operator', mobile: '09121234567' }) }))
  await page.route('**/api/admin/storage/files?*', route => route.fulfill({ json: paged([], { ...pager, total_items: 0 }) }))
  await page.route('**/api/admin/storage/config', route => route.fulfill({ json: success({ id: 108, backend: 'local' }) }))
  await page.route('**/api/admin/storage/providers?*', route => route.fulfill({ json: paged([provider()], pager) }))
  await page.route('**/api/admin/storage/providers/active', route => route.fulfill({ json: success(active ? provider() : undefined) }))
  await page.route('**/api/admin/storage/providers/914/config', route => route.fulfill({ json: success({
    provider_id: 914, is_empty: false, config: { bucket: 'backup-test', region_name: 'us-east-1', endpoint_url: null, addressing_style: 'auto',
      has_aws_access_key_id: true, has_aws_secret_access_key: true, has_aws_session_token: false },
  }) }))
  await page.route('**/api/admin/storage/providers/914/activity', route => {
    expect(route.request().method()).toBe('PATCH')
    expect(route.request().postDataJSON()).toEqual({ is_active: true })
    active = true
    return route.fulfill({ json: success(provider()) })
  })
  await signIn(page, '/#/storage')
  await page.getByRole('button', { name: 'S3 connections' }).click()
  await page.getByRole('button', { name: 'Connection settings' }).click()
  await expect(page.getByLabel('Bucket', { exact: true })).toHaveValue('backup-test')
  await expect(page.getByLabel('Secret access key')).toHaveValue('')
  await page.getByRole('button', { name: 'Cancel', exact: true }).click()
  await page.getByRole('button', { name: 'Activate', exact: true }).click()
  expect(active).toBe(false)
  await page.getByRole('button', { name: 'Confirm', exact: true }).click()
  await expect(page.getByText('Active connection', { exact: false })).toContainText('Backup bucket')
})
