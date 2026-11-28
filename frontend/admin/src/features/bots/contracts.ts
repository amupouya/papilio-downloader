export type Bot = {
  id: number
  telegramId: number
  name: string
  username: string | null
  connected: boolean | null
  checkedAt: string
}

export type BotPage = {
  bots: readonly Bot[]
  total: number
  pages: number
  hasPrevious: boolean
  hasNext: boolean
}

export type Registration =
  | { id: number; status: 'queued' }
  | { id: number; status: 'confirmed'; botId: number }
  | { id: number; status: 'failed'; issue: 'rejected' | 'telegramUnavailable' }

export type BotGateway = {
  list: (page: number) => Promise<BotPage>
  get: (id: number) => Promise<Bot>
  register: (token: string, ownerTelegramId?: number) => Promise<Registration>
  registration: (id: number) => Promise<Registration>
  readBotAPI: () => Promise<number | null>
  saveBotAPI: (apiId: number, apiHash: string) => Promise<number>
}
