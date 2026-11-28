<script setup lang="ts">
import { computed } from 'vue'
import { ConfigProvider } from 'reka-ui'
import { PhMoonStars, PhSun } from '@phosphor-icons/vue'
import englishFlag from '../shared/locale/flags/gb.svg'
import persianFlag from '../shared/locale/flags/ir-lion-and-sun.svg'
import { usePreferences } from '../shared/preferences'
import BrandMark from '../shared/ui/BrandMark.vue'
import UiSelect from '../shared/ui/UiSelect.vue'

defineProps<{ workspace?: boolean }>()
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
  fa: { language: 'زبان پنل', light: 'حالت روشن', dark: 'حالت تیره' },
  en: { language: 'Panel language', light: 'Light mode', dark: 'Dark mode' },
}
const copy = computed(() => shellCopy[locale.value])
</script>

<template>
  <ConfigProvider :dir="direction">
    <div class="site" :data-workspace="workspace">
      <header class="site-header motion-enter">
        <div class="site-brand" lang="en" dir="ltr">
          <BrandMark class="site-logo" />
          <div class="site-wordmark">
            <strong>Papilio</strong>
            <span>Downloader</span>
          </div>
        </div>
        <div class="site-controls">
          <button type="button" class="control icon-control theme-toggle"
            :aria-label="theme === 'light' ? copy.dark : copy.light" @click="toggleTheme">
            <component :is="theme === 'light' ? PhMoonStars : PhSun" :key="theme" class="icon-enter" :size="19" aria-hidden="true" />
          </button>
          <UiSelect v-model="language" :label="copy.language" :options="languages" />
        </div>
      </header>
      <slot :locale="locale" />
    </div>
  </ConfigProvider>
</template>

<style scoped>
.site { min-block-size: 100dvh; padding: 0 clamp(.85rem, 4vw, 3.5rem) 1rem; }
.site[data-workspace='true'] { padding: 0; }
.site-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  max-inline-size: 76rem;
  margin-inline: auto;
  gap: .55rem;
  min-block-size: 4rem;
  border-block-end: 1px solid var(--line);
}
.site-brand, .site-controls { display: flex; align-items: center; gap: .5rem; }
.site[data-workspace='true'] .site-header {
  position: sticky;
  z-index: 3;
  inset-block-start: 0;
  max-inline-size: none;
  min-block-size: 3.45rem;
  padding-inline: clamp(.7rem, 2.3vw, 1.65rem);
  background: var(--surface);
}
.site-brand { font-family: var(--font-latin); white-space: nowrap; }
.site-logo { inline-size: 2.25rem; block-size: 2.25rem; }
.site-wordmark { display: flex; align-items: baseline; gap: inherit; }
.site-brand strong { font-size: 1.08rem; font-weight: 750; letter-spacing: -.03em; }
.site-brand span { color: var(--muted); font-size: .76rem; font-weight: 550; }
.theme-toggle {
  color: var(--muted);
  background: var(--surface);
}
.theme-toggle:hover { color: var(--accent); }
@media (max-width: 460px) {
  .site { padding-inline: .75rem; }
  .site-controls, .site-brand { gap: .35rem; }
  .site-brand strong { font-size: 1rem; }
  .site-brand span { font-size: .72rem; }
  .site-logo { inline-size: 1.9rem; block-size: 1.9rem; }
}
</style>
