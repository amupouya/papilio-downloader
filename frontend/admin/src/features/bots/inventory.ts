import { ref, shallowRef } from 'vue'
import { AdminHttpError } from '../../shared/http/admin'
import type { BotGateway, BotPage } from './contracts'

type ListIssue = 'forbidden' | 'loadFailed'
export function useBotInventory(gateway: BotGateway) {
  const inventory = shallowRef<BotPage>()
  const listIssue = ref<ListIssue>()
  const page = ref(1)
  const loading = ref(false)

  async function load(target = page.value) {
    if (loading.value) return false
    loading.value = true
    listIssue.value = undefined
    page.value = Math.max(1, target)
    try {
      inventory.value = await gateway.list(page.value)
      return true
    } catch (error) {
      listIssue.value = error instanceof AdminHttpError && error.status === 403 ? 'forbidden' : 'loadFailed'
      return false
    } finally {
      loading.value = false
    }
  }

  return { inventory, listIssue, page, loading, load }
}
