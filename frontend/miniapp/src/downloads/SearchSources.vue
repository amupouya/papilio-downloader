<script setup lang="ts">
import { PhPinterestLogo, PhSoundcloudLogo, PhYoutubeLogo } from '@phosphor-icons/vue'
import type { Source } from './contracts'

defineProps<{ label: string; disabled?: boolean; selection?: Source }>()
const emit = defineEmits<{ select: [source: Source] }>()
const sources = [
  { key: 'youtube', label: 'YouTube', icon: PhYoutubeLogo },
  { key: 'soundcloud', label: 'SoundCloud', icon: PhSoundcloudLogo },
  { key: 'pinterest', label: 'Pinterest', icon: PhPinterestLogo },
] as const
</script>

<template>
  <div class="catalogues" :aria-label="label" role="group">
    <button v-for="item in sources" :key="item.key" type="button" :data-source="item.key"
      :aria-pressed="selection === undefined ? undefined : selection === item.key"
      :disabled="disabled" @click="emit('select', item.key)">
      <component :is="item.icon" :size="18" weight="fill" aria-hidden="true" />
      <span>{{ item.label }}</span>
    </button>
  </div>
</template>
