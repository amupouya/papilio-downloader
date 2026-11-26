import { ref, shallowRef } from 'vue'
import { AdminHttpError } from '../../shared/http/admin'
import type { WebhookGateway, WebhookObservation } from './contracts'

type Issue = 'loadFailed' | 'forbidden' | 'missingBot' | 'rejected' | 'invalid' | 'unconfirmed'
type Notice = 'saved' | 'removed'

function statusIssue(error: unknown): Issue {
  if (error instanceof AdminHttpError) {
    if (error.status === 403) return 'forbidden'
    if (error.status === 404) return 'missingBot'
    if (error.code === 'telegram_webhook_rejected') return 'rejected'
  }
  return 'loadFailed'
}

export function useWebhookManagement(botId: number, gateway: WebhookGateway) {
  const observation = shallowRef<WebhookObservation>()
  const issue = ref<Issue>()
  const notice = ref<Notice>()
  const reading = ref(false)
  const writing = ref(false)

  async function refresh() {
    if (reading.value || writing.value) return
    reading.value = true
    issue.value = undefined
    try {
      observation.value = await gateway.observe(botId)
    } catch (error) {
      observation.value = undefined
      issue.value = statusIssue(error)
    } finally {
      reading.value = false
    }
  }

  async function change(apply: () => Promise<void>, done: Notice) {
    if (reading.value || writing.value || !observation.value) return false
    writing.value = true
    notice.value = undefined
    issue.value = undefined
    try {
      await apply()
      notice.value = done
    } catch (error) {
      const result = statusIssue(error)
      const invalid = error instanceof AdminHttpError && error.status === 422
      issue.value = invalid ? 'invalid' : result === 'loadFailed' ? 'unconfirmed' : result
      if (!invalid && result !== 'rejected') observation.value = undefined
    } finally {
      writing.value = false
    }
    if (notice.value) await refresh()
    return notice.value === done
  }

  return {
    observation, issue, notice, reading, writing, refresh,
    save: (baseUrl: string) => change(() => gateway.registerInbox(botId, baseUrl), 'saved'),
    remove: () => change(() => gateway.remove(botId), 'removed'),
  }
}
