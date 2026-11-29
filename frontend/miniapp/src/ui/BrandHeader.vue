<script setup lang="ts">
import { PhMoon, PhSun } from '@phosphor-icons/vue'
import { ref, watch } from 'vue'
import { defaultLogo, type Locale, type Theme } from '../appearance/branding'

import englishFlag from './flags/gb.webp'
import persianFlag from './flags/ir-lion-and-sun.webp'

const props = defineProps<{ name: string; tagline: string | null; logo?: string; locale: Locale; theme: Theme; themeLabel: string }>()
const emit = defineEmits<{ language: []; toggleTheme: [] }>()
const fallback = ref(false)
watch(() => props.logo, () => { fallback.value = false })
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
      <button class="header-control language" type="button" :aria-label="locale === 'fa' ? 'English' : 'تغییر زبان به فارسی'" @click="emit('language')">
        <img :src="locale === 'fa' ? englishFlag : persianFlag" width="20" height="14" alt="">
      </button>
    </div>
  </header>
</template>
