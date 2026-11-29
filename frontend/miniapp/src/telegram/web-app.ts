import { onMounted, onUnmounted, ref, shallowRef } from 'vue'
import { type Theme } from '../appearance/branding'

type TelegramWebApp = {
  initData: string
  colorScheme: Theme
  ready: () => void
  expand: () => void
  onEvent: (event: 'themeChanged', handler: () => void) => void
  offEvent: (event: 'themeChanged', handler: () => void) => void
}

declare global {
  interface Window {
    Telegram?: { WebApp: TelegramWebApp }
  }
}

function loadTelegram(): Promise<TelegramWebApp | undefined> {
  if (window.Telegram?.WebApp) return Promise.resolve(window.Telegram.WebApp)
  return new Promise(resolve => {
    const script = document.createElement('script')
    script.src = 'https://telegram.org/js/telegram-web-app.js'
    script.onload = () => resolve(window.Telegram?.WebApp)
    script.onerror = () => resolve(undefined)
    document.head.append(script)
  })
}

export function useTelegram(enabled: boolean, botId: string | null) {
  const system = window.matchMedia('(prefers-color-scheme: dark)')
  const theme = ref<Theme>(system.matches ? 'dark' : 'light')
  const webApp = shallowRef<TelegramWebApp>()
  const loading = ref(enabled && botId !== null)
  let disposed = false

  function updateTheme() {
    theme.value = webApp.value?.colorScheme ?? (system.matches ? 'dark' : 'light')
  }

  onMounted(async () => {
    system.addEventListener('change', updateTheme)
    if (!loading.value) return
    const telegram = await loadTelegram()
    if (disposed) return
    webApp.value = telegram
    updateTheme()
    telegram?.onEvent('themeChanged', updateTheme)
    telegram?.ready()
    if (telegram?.initData) telegram.expand()
    loading.value = false
  })
  onUnmounted(() => {
    disposed = true
    system.removeEventListener('change', updateTheme)
    webApp.value?.offEvent('themeChanged', updateTheme)
  })

  return { webApp, theme, loading }
}
