import { onMounted, onUnmounted, ref, shallowRef } from 'vue'
import { readLocale, type Locale } from '../ui/locales'
import { defaultBrand, isTemplate, readBrand, type Theme } from './branding'

export function usePreview(params: URLSearchParams) {
  const enabled = params.get('preview') === '1'
  const template = params.get('template')
  const brand = shallowRef({ ...defaultBrand, template: isTemplate(template) ? template : defaultBrand.template })
  const previewLogo = ref<string>()
  const previewLocale = ref<Locale>(readLocale(params.get('lang')) ?? 'en')
  const previewTheme = ref<Theme>(params.get('theme') === 'light' ? 'light' : 'dark')

  function receive(event: MessageEvent) {
    if (event.source !== window.parent || event.origin !== window.location.origin) return
    const message = event.data
    if (message?.type !== 'papilio:miniapp-preview:v1') return
    const next = readBrand(message.branding)
    if (!next) return
    brand.value = next
    previewLogo.value = typeof message.logo === 'string' && message.logo.startsWith('blob:' + window.location.origin + '/')
      ? message.logo : undefined
    previewLocale.value = readLocale(message.locale) ?? 'en'
    previewTheme.value = message.theme === 'light' ? 'light' : 'dark'
  }

  if (enabled && window.parent !== window) {
    onMounted(() => window.addEventListener('message', receive))
    onUnmounted(() => window.removeEventListener('message', receive))
  }

  return { enabled, brand, previewLogo, previewLocale, previewTheme }
}
