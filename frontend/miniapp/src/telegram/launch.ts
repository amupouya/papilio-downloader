const botStorageKey = 'papilio.mini-app.bot-username'
const username = /^[a-z][a-z0-9_]{4,31}$/i

export function telegramLaunch(params: URLSearchParams): string | undefined {
  let bot = params.get('bot')
  try {
    if (bot && username.test(bot)) localStorage.setItem(botStorageKey, bot)
    else if (!params.has('bot_id')) bot = localStorage.getItem(botStorageKey)
  } catch {
    // A valid URL can still be opened when storage is restricted.
  }
  return bot && username.test(bot) ? `https://t.me/${bot}` : undefined
}

export function isStandalone(): boolean {
  const mobile = navigator as Navigator & { standalone?: boolean }
  return window.matchMedia('(display-mode: standalone)').matches || mobile.standalone === true
}
