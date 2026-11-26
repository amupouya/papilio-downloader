import { ref, shallowRef } from 'vue'
import { AdminHttpError } from '../../shared/http/admin'
import type { Bot, BotGateway, BotPage } from './contracts'

type ListIssue = 'forbidden' | 'loadFailed'
type RegistrationIssue = 'rejected' | 'invalid' | 'forbidden' | 'telegramUnavailable' | 'unconfirmed'

function registerIssue(error: unknown): RegistrationIssue {
  if (error instanceof AdminHttpError) {
    if (error.status === 403) return 'forbidden'
    if (error.code === 'telegram_bot_rejected') return 'rejected'
    if (error.code === 'telegram_bot_unconfirmed') return 'telegramUnavailable'
    if (error.status === 422) return 'invalid'
  }
  return 'unconfirmed'
}

export function useBotInventory(gateway: BotGateway) {
  const inventory = shallowRef<BotPage>()
  const listIssue = ref<ListIssue>()
  const registrationIssue = ref<RegistrationIssue>()
  const confirmed = shallowRef<Bot>()
  const page = ref(1)
  const loading = ref(false)
  const submitting = ref(false)
  const requiresRefresh = ref(false)

  async function load(target = page.value) {
    if (loading.value) return false
    loading.value = true
    listIssue.value = undefined
    page.value = Math.max(1, target)
    try {
      inventory.value = await gateway.list(page.value)
      requiresRefresh.value = false
      return true
    } catch (error) {
      listIssue.value = error instanceof AdminHttpError && error.status === 403 ? 'forbidden' : 'loadFailed'
      return false
    } finally {
      loading.value = false
    }
  }

  async function register(token: string) {
    if (submitting.value || requiresRefresh.value) return false
    submitting.value = true
    registrationIssue.value = undefined
    confirmed.value = undefined
    try {
      confirmed.value = await gateway.register(token)
      return true
    } catch (error) {
      registrationIssue.value = registerIssue(error)
      requiresRefresh.value = registrationIssue.value === 'unconfirmed'
      return false
    } finally {
      submitting.value = false
    }
  }

  function clearRegistrationIssue() {
    if (!requiresRefresh.value) registrationIssue.value = undefined
  }

  return {
    inventory, listIssue, registrationIssue, confirmed, page, loading, submitting, requiresRefresh,
    load, register, clearRegistrationIssue,
  }
}
