export type PromotionChannel = { id: number; username: string; title: string; active: boolean }

export type PromotionPage = {
  channels: readonly PromotionChannel[]
  pages: number
  hasPrevious: boolean
  hasNext: boolean
}

export type PromotionGateway = {
  list: (botId: number, page: number) => Promise<PromotionPage>
  setActive: (botId: number, id: number, active: boolean) => Promise<PromotionChannel>
}
