import { onMounted, onUnmounted, ref, shallowRef } from 'vue'

type TelegramWebApp = {
  initData: string
  ready: () => void
  expand: () => void
  isVersionAtLeast?: (version: string) => boolean
  setHeaderColor?: (color: string) => void
  setBackgroundColor?: (color: string) => void
  setBottomBarColor?: (color: string) => void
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

export function useTelegram(enabled: boolean) {
  const webApp = shallowRef<TelegramWebApp>()
  const loading = ref(enabled)
  let disposed = false

  onMounted(async () => {
    if (!enabled) return
    const telegram = await loadTelegram()
    if (disposed) return
    if (telegram?.initData) {
      webApp.value = telegram
      telegram.ready()
      telegram.expand()
    }
    loading.value = false
  })
  onUnmounted(() => { disposed = true })

  return { webApp, loading }
}

export function colorTelegramChrome(telegram: TelegramWebApp, color: string) {
  if (telegram.isVersionAtLeast?.('6.9')) telegram.setHeaderColor?.(color)
  if (telegram.isVersionAtLeast?.('6.1')) telegram.setBackgroundColor?.(color)
  if (telegram.isVersionAtLeast?.('7.10')) telegram.setBottomBarColor?.(color)
}
