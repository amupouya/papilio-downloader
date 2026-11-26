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

export type BotGateway = {
  list: (page: number) => Promise<BotPage>
  register: (token: string) => Promise<Bot>
}
