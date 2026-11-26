import { computed, ref, watch } from 'vue'

export type Locale = 'fa' | 'en'
export type Theme = 'light' | 'dark'

const localeKey = 'papilio-downloader.admin.locale'
const themeKey = 'papilio-downloader.admin.theme'

export function usePreferences() {
  const locale = ref<Locale>(localStorage.getItem(localeKey) === 'en' ? 'en' : 'fa')
  const theme = ref<Theme>(localStorage.getItem(themeKey) === 'dark' ? 'dark' : 'light')
  const direction = computed(() => (locale.value === 'fa' ? 'rtl' : 'ltr'))

  watch(locale, (value) => {
    document.documentElement.lang = value
    document.documentElement.dir = direction.value
    document.title = value === 'fa' ? 'پنل مدیریت پاپیلیو' : 'Papilio Downloader Admin'
    localStorage.setItem(localeKey, value)
  }, { immediate: true, flush: 'sync' })

  watch(theme, (value) => {
    document.documentElement.dataset.theme = value
    localStorage.setItem(themeKey, value)
  }, { immediate: true, flush: 'sync' })

  function toggleTheme() {
    theme.value = theme.value === 'light' ? 'dark' : 'light'
  }

  return { locale, theme, direction, toggleTheme }
}
