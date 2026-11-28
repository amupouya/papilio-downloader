import type { Page } from '../../shared/http/pages'

export type PromotionChannel = { id: number; username: string; title: string; active: boolean; banner: string | null; chatId: number | null }
export type Membership = { userId: number; member: boolean; at: string }
export type MembershipEvent = Membership & { id: number; updateId: number }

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
  get: (botId: number, id: number, signal: AbortSignal) => Promise<PromotionChannel>
  memberships: (botId: number, id: number, userId: string, page: number, signal: AbortSignal) => Promise<Page<MembershipEvent>>
  membership: (botId: number, id: number, userId: string, signal: AbortSignal) => Promise<Membership>
}
