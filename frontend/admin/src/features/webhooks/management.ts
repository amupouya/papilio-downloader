import { computed, onScopeDispose, ref, shallowRef } from 'vue'
import { AdminHttpError } from '../../shared/http/admin'
import type { ExternalWebhook, WebhookChange, WebhookGateway, WebhookObservation } from './contracts'
import type { PendingWebhook, WebhookNotice, WebhookTracking } from './tracking'

type Issue = 'loadFailed' | 'forbidden' | 'missingBot' | 'rejected' | 'invalid' | 'unconfirmed' | 'changeUnavailable' | 'changePending'

function statusIssue(error: unknown): Issue {
  if (error instanceof AdminHttpError) {
    if (error.status === 403) return 'forbidden'
    if (error.status === 404) return 'missingBot'
    if (error.status === 409) return 'changePending'
    if (error.status === 422) return 'invalid'
    if (error.code === 'telegram_webhook_rejected') return 'rejected'
  }
  return 'loadFailed'
}

export function useWebhookManagement(botId: number, gateway: WebhookGateway, tracking: WebhookTracking) {
  const observation = shallowRef<WebhookObservation>()
  const issue = ref<Issue>()
  const notice = ref<WebhookNotice>()
  const pending = computed(() => tracking.get(botId))
  const reading = ref(false)
  const writing = ref(false)
  let disposed = false
  onScopeDispose(() => { disposed = true })

  async function observeChange(change: PendingWebhook) {
    for (let attempt = 0; attempt < 8 && !disposed; attempt++) {
      const result = await gateway.change(botId, change.id)
      if (disposed) break
      if (result.status === 'applied') {
        tracking.delete(botId)
        notice.value = change.notice
        break
      }
      if (result.status === 'unconfirmed' || result.status === 'rejected') {
        tracking.delete(botId)
        issue.value = result.status
        if (result.status === 'unconfirmed') observation.value = undefined
        break
      }
      if (attempt < 7) await new Promise<void>(resolve => window.setTimeout(resolve, 1_000))
    }
  }

  async function refresh() {
    if (disposed || reading.value || writing.value) return
    reading.value = true
    issue.value = undefined
    try {
      if (pending.value) await observeChange(pending.value)
      if (!pending.value && !issue.value && !disposed) {
        observation.value = await gateway.observe(botId)
      }
    } catch (error) {
      observation.value = undefined
      issue.value = pending.value ? 'changeUnavailable' : statusIssue(error)
    } finally {
      reading.value = false
    }
  }

  async function change(apply: () => Promise<WebhookChange>, done: WebhookNotice) {
    if (disposed || reading.value || writing.value || pending.value || !observation.value) return false
    writing.value = true
    notice.value = undefined
    issue.value = undefined
    try {
      const accepted = await apply()
      tracking.set(botId, { id: accepted.id, notice: done })
    } catch (error) {
      const result = statusIssue(error)
      issue.value = result === 'loadFailed' ? 'unconfirmed' : result
      if (result !== 'invalid' && result !== 'rejected') observation.value = undefined
    } finally {
      writing.value = false
    }
    if (pending.value) await refresh()
    return notice.value === done
  }

  return {
    observation, issue, notice, pending, reading, writing, refresh,
    save: (baseUrl: string) => change(() => gateway.registerInbox(botId, baseUrl), 'saved'),
    saveExternal: (input: ExternalWebhook) => change(() => gateway.registerExternal(botId, input), 'saved'),
    remove: () => change(() => gateway.remove(botId), 'removed'),
  }
}
