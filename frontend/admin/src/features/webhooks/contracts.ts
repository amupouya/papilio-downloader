export type WebhookObservation = {
  registered: boolean
  host: string | null
  pendingUpdates: number
  allowedUpdates: readonly string[] | null
  maxConnections: number | null
  lastErrorAt: string | null
}

export type WebhookChange = {
  id: number
  status: 'queued' | 'running' | 'applied' | 'rejected' | 'unconfirmed'
}
export type ExternalWebhook = { url: string; secret_token: string; allowed_updates: string[] }

export type WebhookGateway = {
  change: (botId: number, id: number) => Promise<WebhookChange>
  observe: (botId: number) => Promise<WebhookObservation>
  registerInbox: (botId: number, baseUrl: string) => Promise<WebhookChange>
  registerExternal: (botId: number, input: ExternalWebhook) => Promise<WebhookChange>
  remove: (botId: number) => Promise<WebhookChange>
}
