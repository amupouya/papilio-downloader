<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { PhCheck, PhCopy, PhWarningCircle } from '@phosphor-icons/vue'
import type { Locale } from '../preferences'

const props = defineProps<{ value: string | number; label: string; locale: Locale }>()
const state = ref<'copied' | 'blocked'>()
const feedback = computed(() => state.value === 'copied'
  ? props.locale === 'fa' ? 'کپی شد' : 'Copied'
  : props.locale === 'fa' ? 'کپی نشد؛ مقدار را انتخاب کن' : 'Could not copy. Select the value to copy it.')
let timer: ReturnType<typeof setTimeout> | undefined

async function copy() {
  const value = props.value
  try {
    await navigator.clipboard.writeText(String(value))
    if (props.value === value) state.value = 'copied'
  } catch {
    if (props.value === value) state.value = 'blocked'
  }
  clearTimeout(timer)
  timer = setTimeout(() => { state.value = undefined }, 2300)
}

watch(() => props.value, () => { state.value = undefined })
onBeforeUnmount(() => clearTimeout(timer))
</script>

<template>
  <span class="copy-value" :data-state="state">
    <bdi dir="ltr">{{ value }}</bdi>
    <button type="button" :aria-label="label" :title="label" @click="copy">
      <PhCheck v-if="state === 'copied'" class="icon-enter" :size="13" weight="bold" aria-hidden="true" />
      <PhWarningCircle v-else-if="state === 'blocked'" :size="13" aria-hidden="true" />
      <PhCopy v-else :size="13" aria-hidden="true" />
    </button>
    <span class="copy-status" role="status"><span v-if="state" class="motion-enter">{{ feedback }}</span></span>
  </span>
</template>

<style scoped>
.copy-value { position: relative; display: inline-flex; align-items: center; gap: .14rem; vertical-align: middle; min-inline-size: 0; }
.copy-value bdi { color: var(--soft); font-family: var(--font-mono); font-size: .92em; font-variant-numeric: tabular-nums; user-select: all; overflow-wrap: anywhere; }
.copy-value button { display: inline-grid; place-items: center; flex: none; inline-size: 1.5rem; block-size: 1.5rem; padding: 0; border: 0; border-radius: 5px; background: transparent; color: var(--muted); transition: background var(--motion-fast), color var(--motion-fast); }
.copy-value button:hover, .copy-value button:focus-visible { color: var(--accent); background: var(--accent-soft); }
.copy-value[data-state='copied'] button { color: var(--trend-stored); }
.copy-value[data-state='blocked'] button { color: var(--danger); }
.copy-status > span { position: absolute; z-index: 3; inset-block-end: calc(100% + .3rem); inset-inline-start: 0; padding: .2rem .42rem; color: var(--surface); background: var(--ink); border-radius: 5px; box-shadow: var(--shadow); white-space: nowrap; font: 550 .69rem/1.45 var(--font-latin); }
.copy-value:dir(rtl) .copy-status > span { font-family: var(--font-persian); }
</style>
