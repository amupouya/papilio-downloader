import { shallowReactive } from 'vue'

export type WebhookNotice = 'saved' | 'removed'
export type PendingWebhook = { id: number; notice: WebhookNotice }
export type WebhookTracking = Map<number, PendingWebhook>

export function createWebhookTracking(): WebhookTracking {
  return shallowReactive(new Map<number, PendingWebhook>())
}
