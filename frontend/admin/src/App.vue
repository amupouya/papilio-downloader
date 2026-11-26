<script setup lang="ts">
import { computed } from 'vue'
import { ConfigProvider } from 'reka-ui'
import { PhMoonStars, PhSun } from '@phosphor-icons/vue'
import AuthView from './features/auth/AuthView.vue'
import englishFlag from './shared/locale/flags/gb.svg'
import persianFlag from './shared/locale/flags/ir-lion-and-sun.svg'
import { usePreferences } from './shared/preferences'
import BrandMark from './shared/ui/BrandMark.vue'
import UiSelect from './shared/ui/UiSelect.vue'

const { locale, theme, direction, toggleTheme } = usePreferences()
const language = computed({
  get: () => locale.value,
  set: (value: string) => { if (value === 'fa' || value === 'en') locale.value = value },
})
const languages = [
  { value: 'fa', label: 'فارسی', lang: 'fa', image: persianFlag },
  { value: 'en', label: 'English', lang: 'en', image: englishFlag },
]
const shellCopy = {
  fa: { language: 'زبان پنل', light: 'حالت روشن', dark: 'حالت تیره', product: 'پنل مدیریت' },
  en: { language: 'Panel language', light: 'Light mode', dark: 'Dark mode', product: 'Administration panel' },
}
const copy = computed(() => shellCopy[locale.value])
</script>

<template>
  <ConfigProvider :dir="direction">
    <div class="site">
      <header class="site-header">
        <div class="site-brand">
          <BrandMark class="site-logo" />
          <div lang="en" dir="ltr">
            <strong>Papilio</strong>
            <span>DOWNLOADER</span>
          </div>
        </div>
        <div class="site-controls">
          <button type="button" class="control theme-toggle"
            :aria-label="theme === 'light' ? copy.dark : copy.light" @click="toggleTheme">
            <component :is="theme === 'light' ? PhMoonStars : PhSun" :size="19" aria-hidden="true" />
          </button>
          <UiSelect v-model="language" :label="copy.language" :options="languages" />
        </div>
      </header>
      <AuthView :locale="locale" />
      <footer class="site-footer">
        <span lang="en" dir="ltr">Papilio Downloader</span>
        <span>{{ copy.product }}</span>
      </footer>
    </div>
  </ConfigProvider>
</template>

<style scoped>
.site { padding: 1.75rem clamp(1rem, 5vw, 5rem) 1rem; }
.site-header, .site-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  max-inline-size: 76rem;
  margin-inline: auto;
  gap: 1rem;
}
.site-header { margin-block-end: clamp(1.45rem, 4.1vh, 3.25rem); }
.site-brand, .site-controls { display: flex; align-items: center; gap: .65rem; }
.site-logo { inline-size: 2.75rem; block-size: 2.75rem; }
.site-brand strong, .site-brand span { display: block; font-family: 'Inter Variable', system-ui, sans-serif; }
.site-brand strong { font-size: 1.2rem; line-height: 1.2; font-weight: 800; letter-spacing: -.055em; }
.site-brand span { color: var(--muted); font-size: .58rem; line-height: 1.25; font-weight: 730; letter-spacing: .15em; }
.theme-toggle {
  justify-content: center;
  padding: 0;
  inline-size: 2.75rem;
  min-block-size: 2.75rem;
  color: var(--muted);
  background: var(--surface);
}
.theme-toggle:hover { color: var(--accent); }
.site-footer { margin-block-start: 1.15rem; color: var(--muted); font-size: .75rem; }
.site-footer span[lang='en'] { font-family: 'Inter Variable', system-ui, sans-serif; }
@media (max-width: 460px) {
  .site { padding: .95rem .75rem; }
  .site-controls { gap: .4rem; }
  .site-brand { gap: .4rem; }
  .site-logo { inline-size: 2.4rem; block-size: 2.4rem; }
  .site-brand strong { font-size: 1.1rem; }
}
</style>
