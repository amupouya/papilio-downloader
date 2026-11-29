<script setup lang="ts">
import { PhArrowDown, PhMagnifyingGlass } from '@phosphor-icons/vue'
import type { MiniAppCopy } from './copy'

defineProps<{ copy: MiniAppCopy }>()
const active = defineModel<'links' | 'search'>({ required: true })
</script>

<template>
  <nav class="mode-switch" :aria-label="copy.app">
    <button type="button" :aria-pressed="active === 'links'" @click="active = 'links'">
      <PhArrowDown :size="21" weight="bold" aria-hidden="true" /><span>{{ copy.links }}</span>
    </button>
    <button type="button" :aria-pressed="active === 'search'" @click="active = 'search'">
      <PhMagnifyingGlass :size="21" weight="bold" aria-hidden="true" /><span>{{ copy.search }}</span>
    </button>
  </nav>
</template>
