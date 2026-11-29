import { AdminHttpError, isRecord, type AdminRequest } from '../../shared/http/admin'

export type MiniAppTemplate = 'focus' | 'studio' | 'compact'

export type MiniAppBranding = {
  template: MiniAppTemplate
  brand_name: string | null
  tagline: string | null
  accent: string | null
  light_background: string | null
  dark_background: string | null
  logo: string | null
}

export type MiniAppAppearanceGateway = {
  branding: (id: number) => Promise<MiniAppBranding>
  saveBranding: (id: number, branding: MiniAppBranding) => Promise<MiniAppBranding>
}

export const isColor = (value: string) => /^#[0-9a-f]{6}$/i.test(value)

function nullableText(value: unknown): value is string | null {
  return value === null || typeof value === 'string'
}

function readBranding(data: unknown): MiniAppBranding {
  if (!isRecord(data)) throw new AdminHttpError(502)
  const { template, brand_name, tagline, accent, light_background, dark_background, logo } = data
  if ((template !== 'focus' && template !== 'studio' && template !== 'compact')
    || !nullableText(brand_name) || !nullableText(tagline) || !nullableText(logo)
    || !nullableText(accent) || !nullableText(light_background) || !nullableText(dark_background)) {
    throw new AdminHttpError(502)
  }
  return { template, brand_name, tagline, accent, light_background, dark_background, logo }
}

export function createMiniAppAppearanceGateway(request: AdminRequest): MiniAppAppearanceGateway {
  const path = (id: number) => `/telegram/bots/${id}/mini-app/appearance` as const
  return {
    async branding(id) {
      return readBranding((await request(path(id))).data)
    },
    async saveBranding(id, branding) {
      const saved = await request(path(id), {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(branding),
      })
      return readBranding(saved.data)
    },
  }
}
