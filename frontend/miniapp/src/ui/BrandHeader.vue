<script setup lang="ts">
import { ref, watch } from 'vue'
import { defaultLogo, type Locale } from '../appearance/branding'

import englishFlag from './flags/gb.webp'
import persianFlag from './flags/ir-lion-and-sun.webp'

const props = defineProps<{ name: string; tagline: string | null; logo?: string; locale: Locale }>()
const emit = defineEmits<{ language: [] }>()
const fallback = ref(false)
watch(() => props.logo, () => { fallback.value = false })
</script>

<template>
  <header class="brand-header">
    <button class="language" type="button" :aria-label="locale === 'fa' ? 'English' : 'تغییر زبان به فارسی'" @click="emit('language')">
      <img :src="locale === 'fa' ? englishFlag : persianFlag" width="18" height="12" alt="">
      <span>{{ locale === 'fa' ? 'EN' : 'فا' }}</span>
    </button>
    <div class="brand-lockup">
      <img :src="logo && !fallback ? logo : defaultLogo" class="brand-mark" width="56" height="56" alt="" @error="fallback = true">
      <div>
        <h1 dir="auto">{{ name }}</h1>
        <p v-if="tagline" dir="auto">{{ tagline }}</p>
      </div>
    </div>
  </header>
</template>
