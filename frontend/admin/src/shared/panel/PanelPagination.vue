<script setup lang="ts">
import { computed } from 'vue'
import { PhCaretLeft, PhCaretRight } from '@phosphor-icons/vue'
import type { Locale } from '../preferences'
import UiButton from '../ui/UiButton.vue'

const props = defineProps<{ locale: Locale; page: number; pages: number; previous: boolean; next: boolean }>()
const emit = defineEmits<{ change: [page: number] }>()
const number = computed(() => new Intl.NumberFormat(props.locale))
</script>

<template>
  <footer v-if="pages > 1" class="panel-pagination">
    <p>{{ locale === 'fa' ? `صفحهٔ ${number.format(page)} از ${number.format(pages)}` : `Page ${number.format(page)} of ${number.format(pages)}` }}</p>
    <div>
      <UiButton variant="secondary" :disabled="!previous" @click="emit('change', page - 1)">
        <template #icon><PhCaretLeft class="directional-icon" :size="14" aria-hidden="true" /></template>
        {{ locale === 'fa' ? 'قبلی' : 'Previous' }}
      </UiButton>
      <UiButton variant="secondary" :disabled="!next" @click="emit('change', page + 1)">
        {{ locale === 'fa' ? 'بعدی' : 'Next' }}
        <PhCaretRight class="directional-icon" :size="14" aria-hidden="true" />
      </UiButton>
    </div>
  </footer>
</template>
