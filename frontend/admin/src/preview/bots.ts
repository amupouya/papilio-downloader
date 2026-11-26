import type { Bot, BotGateway } from '../features/bots/contracts'

const samples: readonly Bot[] = [
  { id: 1, telegramId: 100200300, name: 'Papilio Media', username: 'papilio_media_bot', connected: true, checkedAt: '2026-11-26T09:20:00Z' },
  { id: 2, telegramId: 100200301, name: 'Clip Studio', username: 'clip_studio_bot', connected: false, checkedAt: '2026-11-26T09:18:00Z' },
  { id: 3, telegramId: 100200302, name: 'Archive Inbox', username: null, connected: null, checkedAt: '2026-11-26T09:15:00Z' },
]

export function sampleBots(empty: boolean): BotGateway {
  const bots = empty ? [] : [...samples]

  return {
    async list() {
      return { bots: [...bots], total: bots.length, pages: bots.length ? 1 : 0, hasPrevious: false, hasNext: false }
    },
    async register() {
      const existing = bots.findIndex(item => item.telegramId === 123456789)
      const bot: Bot = {
        id: bots[existing]?.id ?? bots.length + 1,
        telegramId: 123456789,
        name: 'Preview Media',
        username: 'preview_media_bot',
        connected: true,
        checkedAt: new Date().toISOString(),
      }
      if (existing === -1) bots.push(bot)
      else bots[existing] = bot
      return bot
    },
  }
}
