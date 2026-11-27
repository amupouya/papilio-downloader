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

export type WebhookGateway = {
  change: (botId: number, id: number) => Promise<WebhookChange>
  observe: (botId: number) => Promise<WebhookObservation>
  registerInbox: (botId: number, baseUrl: string) => Promise<WebhookChange>
  remove: (botId: number) => Promise<WebhookChange>
}
