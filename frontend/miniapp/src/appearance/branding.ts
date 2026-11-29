export type Template = 'focus' | 'studio' | 'compact'
export type Theme = 'light' | 'dark'
export type Locale = 'en' | 'fa'

export type Branding = {
  template: Template
  brand_name: string | null
  tagline: string | null
  accent: string | null
  light_background: string | null
  dark_background: string | null
}

export const defaultBrand: Branding = {
  template: 'focus',
  brand_name: null,
  tagline: null,
  accent: null,
  light_background: null,
  dark_background: null,
}

export const defaultLogo = import.meta.env.BASE_URL + 'papilio.svg'

const palettes = {
  focus: { accent: '#5c4cda', light: '#f5f4fb', dark: '#171622' },
  studio: { accent: '#6651d6', light: '#eeeaf9', dark: '#1c172e' },
  compact: { accent: '#087d71', light: '#f1f6f4', dark: '#121e20' },
}

export function isColor(value: unknown): value is string {
  return typeof value === 'string' && /^#[0-9a-f]{6}$/i.test(value)
}

export function isTemplate(value: unknown): value is Template {
  return value === 'focus' || value === 'studio' || value === 'compact'
}

export function readBrand(value: unknown): Branding | undefined {
  if (!value || typeof value !== 'object' || !('template' in value) || !isTemplate(value.template)) return
  const input = value as Record<string, unknown>
  return {
    template: value.template,
    brand_name: typeof input.brand_name === 'string' ? input.brand_name.slice(0, 40) : null,
    tagline: typeof input.tagline === 'string' ? input.tagline.slice(0, 100) : null,
    accent: isColor(input.accent) ? input.accent : null,
    light_background: isColor(input.light_background) ? input.light_background : null,
    dark_background: isColor(input.dark_background) ? input.dark_background : null,
  }
}

function luminance(color: string) {
  const rgb = [1, 3, 5].map(index => {
    const channel = parseInt(color.slice(index, index + 2), 16) / 255
    return channel <= 0.04045 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4
  })
  return (rgb[0] ?? 0) * 0.2126 + (rgb[1] ?? 0) * 0.7152 + (rgb[2] ?? 0) * 0.0722
}

export function brandStyle(branding: Branding, theme: Theme) {
  const palette = palettes[branding.template]
  const accent = branding.accent ?? palette.accent
  const background = theme === 'dark' ? branding.dark_background ?? palette.dark : branding.light_background ?? palette.light
  const lightSurface = luminance(background) >= 0.179
  return {
    '--accent': accent,
    '--on-accent': luminance(accent) >= 0.179 ? '#090913' : '#fff',
    '--background': background,
    '--ink': lightSurface ? '#181721' : '#f5f3ff',
    '--surface-base': lightSurface ? '#fff' : '#191824',
    colorScheme: lightSurface ? 'light' : 'dark',
  }
}
