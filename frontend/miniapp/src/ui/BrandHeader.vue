<script setup lang="ts">
import { PhMoon, PhSun } from '@phosphor-icons/vue'
import { ref, watch } from 'vue'
import { defaultLogo, type Theme } from '../appearance/branding'
import { languages, readLocale, type Locale } from './locales'

const props = defineProps<{ name: string; tagline: string | null; logo?: string; locale: Locale; theme: Theme; themeLabel: string; languageLabel: string }>()
const emit = defineEmits<{ language: [Locale]; toggleTheme: [] }>()
const fallback = ref(false)
watch(() => props.logo, () => { fallback.value = false })

function changeLanguage(event: Event) {
  const language = readLocale((event.currentTarget as HTMLSelectElement).value)
  if (language) emit('language', language)
}
</script>

<template>
  <header class="brand-header">
    <div class="brand-lockup">
      <img :src="logo && !fallback ? logo : defaultLogo" class="brand-mark" width="42" height="42" alt="" @error="fallback = true">
      <div>
        <h1 dir="auto">{{ name }}</h1>
        <p v-if="tagline" dir="auto">{{ tagline }}</p>
      </div>
    </div>
    <div class="header-actions">
      <button class="header-control" type="button" :title="themeLabel" :aria-label="themeLabel" @click="emit('toggleTheme')">
        <PhSun v-if="theme === 'dark'" :size="19" aria-hidden="true" />
        <PhMoon v-else :size="19" aria-hidden="true" />
      </button>
      <div class="header-control language">
        <img :src="languages[locale].flag" width="20" height="14" alt="">
        <select :value="locale" :title="languageLabel" :aria-label="languageLabel" @change="changeLanguage">
          <option v-for="(language, code) in languages" :key="code" :value="code" :lang="code">{{ language.label }}</option>
        </select>
      </div>
    </div>
  </header>
</template>
