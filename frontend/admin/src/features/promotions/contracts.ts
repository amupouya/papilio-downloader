export type PromotionChannel = { id: number; username: string; title: string; active: boolean; banner: string | null }

export type PromotionChange = { active: boolean } | { banner_url: string | null }

export type PromotionPage = {
  channels: readonly PromotionChannel[]
  pages: number
  hasPrevious: boolean
  hasNext: boolean
}

export type PromotionGateway = {
  list: (botId: number, page: number) => Promise<PromotionPage>
  register: (botId: number, username: string) => Promise<PromotionChannel>
  change: (botId: number, id: number, input: PromotionChange) => Promise<PromotionChannel>
}
