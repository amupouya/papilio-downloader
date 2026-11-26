export type WebhookObservation = {
  registered: boolean
  host: string | null
  pendingUpdates: number
  allowedUpdates: readonly string[] | null
  maxConnections: number | null
  lastErrorAt: string | null
}

export type WebhookGateway = {
  observe: (botId: number) => Promise<WebhookObservation>
  registerInbox: (botId: number, baseUrl: string) => Promise<void>
  remove: (botId: number) => Promise<void>
}
