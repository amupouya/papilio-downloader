import { onScopeDispose, ref, shallowRef } from 'vue'
import { AdminHttpError } from '../../shared/http/admin'
import type { Bot, BotGateway } from './contracts'

type RegistrationIssue = 'rejected' | 'invalid' | 'forbidden' | 'telegramUnavailable' | 'unconfirmed' | 'statusUnavailable'

export function useBotRegistration(gateway: BotGateway) {
  const attemptId = ref<number>()
  const issue = ref<RegistrationIssue>()
  const confirmed = shallowRef<Bot>()
  const busy = ref(false)
  const requiresRefresh = ref(false)
  let disposed = false
  onScopeDispose(() => { disposed = true })

  async function observe(id: number) {
    for (let poll = 0; poll < 8 && !disposed; poll++) {
      const result = await gateway.registration(id)
      if (disposed) break
      if (result.status === 'confirmed') {
        const bot = await gateway.get(result.botId)
        if (!disposed) {
          confirmed.value = bot
          attemptId.value = undefined
        }
        break
      }
      if (result.status === 'failed') {
        issue.value = result.issue
        attemptId.value = undefined
        break
      }
      if (poll < 7) await new Promise<void>(resolve => window.setTimeout(resolve, 1_000))
    }
  }

  async function check() {
    if (disposed || attemptId.value === undefined || busy.value) return
    busy.value = true
    issue.value = undefined
    try {
      await observe(attemptId.value)
    } catch {
      issue.value = 'statusUnavailable'
    } finally {
      busy.value = false
    }
  }

  async function submit(token: string, ownerTelegramId?: number) {
    if (busy.value || requiresRefresh.value || attemptId.value !== undefined) return
    busy.value = true
    issue.value = undefined
    confirmed.value = undefined
    try {
      const accepted = await gateway.register(token, ownerTelegramId)
      attemptId.value = accepted.id
    } catch (error) {
      if (error instanceof AdminHttpError && error.status === 403) issue.value = 'forbidden'
      else if (error instanceof AdminHttpError && error.status === 422) issue.value = 'invalid'
      else {
        issue.value = 'unconfirmed'
        requiresRefresh.value = true
      }
    } finally {
      busy.value = false
    }
    await check()
  }

  function clearIssue() {
    if (!requiresRefresh.value && attemptId.value === undefined) issue.value = undefined
  }

  function reconcileSubmission() {
    requiresRefresh.value = false
    issue.value = undefined
  }

  return { attemptId, issue, confirmed, busy, requiresRefresh, submit, check, clearIssue, reconcileSubmission }
}
