import { computed, ref, shallowRef } from 'vue'
import { AdminHttpError } from '../../shared/http/admin'
import type { PromotionChannel, PromotionChange, PromotionGateway, PromotionPage } from './contracts'

type Issue = 'forbidden' | 'loadFailed' | 'adminRequired' | 'channelUnreadable' | 'telegramUnavailable' | 'invalid' | 'unconfirmed'
type WriteTarget = number | 'register'

export function usePromotionChannels(botId: number, gateway: PromotionGateway) {
  const inventory = shallowRef<PromotionPage>()
  const page = ref(1)
  const reading = ref(false)
  const changing = ref<WriteTarget>()
  const issue = ref<Issue>()
  const needsRefresh = ref(false)
  const busy = computed(() => reading.value || changing.value !== undefined)

  async function load(target = page.value) {
    if (busy.value) return
    reading.value = true
    issue.value = undefined
    try {
      inventory.value = await gateway.list(botId, target)
      page.value = target
      needsRefresh.value = false
    } catch (error) {
      if (error instanceof AdminHttpError && error.status === 403) {
        inventory.value = undefined
        issue.value = 'forbidden'
      } else {
        issue.value = 'loadFailed'
        needsRefresh.value = true
      }
    } finally {
      reading.value = false
    }
  }

  async function write(target: WriteTarget, request: () => Promise<PromotionChannel>) {
    const current = inventory.value
    if (!current || busy.value || needsRefresh.value) return
    changing.value = target
    issue.value = undefined
    try {
      const updated = await request()
      inventory.value = { ...current, channels: current.channels.map(item => item.id === updated.id ? updated : item) }
      return updated
    } catch (error) {
      const response = error instanceof AdminHttpError ? error : undefined
      if (response?.status === 403) {
        inventory.value = undefined
        issue.value = 'forbidden'
      } else if (response?.code === 'promotion_bot_admin_required') {
        issue.value = 'adminRequired'
      } else if (response?.code === 'promotion_channel_required' || response?.code === 'promotion_channel_unreadable') {
        issue.value = 'channelUnreadable'
      } else if (response?.code === 'promotion_channel_unavailable') {
        issue.value = 'telegramUnavailable'
      } else if (response?.status === 400 || response?.status === 422) {
        issue.value = 'invalid'
      } else {
        issue.value = 'unconfirmed'
        needsRefresh.value = true
      }
    } finally {
      changing.value = undefined
    }
  }

  async function register(username: string) {
    const channel = await write('register', () => gateway.register(botId, username))
    if (channel) await load(1)
    return channel
  }

  function change(id: number, input: PromotionChange) {
    return write(id, () => gateway.change(botId, id, input))
  }

  return { inventory, page, reading, changing, busy, issue, needsRefresh, load, register, change }
}
