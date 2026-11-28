<script setup lang="ts">
import { computed, useTemplateRef, watch } from 'vue'
import { PhPaperclip, PhX } from '@phosphor-icons/vue'
import type { Locale } from '../preferences'

const props = defineProps<{ id: string; label: string; locale: Locale; accept?: string; disabled?: boolean }>()
const file = defineModel<File | undefined>({ required: true })
const input = useTemplateRef<HTMLInputElement>('input')
const copy = computed(() => props.locale === 'fa'
  ? { choose: 'انتخاب', empty: 'فایلی انتخاب نشده', clear: 'برداشتن فایل' }
  : { choose: 'Browse', empty: 'No file selected', clear: 'Clear selected file' })
watch(file, value => { if (!value && input.value) input.value.value = '' })
</script>

<template>
  <div class="field file-field">
    <label :for="id">{{ label }}</label>
    <div class="file-control-row">
      <label class="control file-picker" :data-disabled="!!disabled">
        <input :id="id" ref="input" type="file" :accept="accept" :disabled="disabled" :aria-label="label" @change="file = input?.files?.[0]" />
        <span class="file-browse" aria-hidden="true"><PhPaperclip :size="15" />{{ copy.choose }}</span>
        <bdi v-if="file" class="file-filename">{{ file.name }}</bdi>
        <span v-else class="file-empty">{{ copy.empty }}</span>
      </label>
      <button v-if="file" type="button" class="control icon-control icon-enter" :aria-label="copy.clear" :title="copy.clear" :disabled="disabled" @click="file = undefined">
        <PhX :size="14" aria-hidden="true" />
      </button>
    </div>
  </div>
</template>

<style scoped>
.file-field { min-inline-size: 0; }
.file-control-row { display: flex; gap: .25rem; align-items: center; min-inline-size: 0; }
.file-picker { position: relative; display: flex; align-items: center; flex: 1 1 auto; gap: .45rem; inline-size: 100%; min-inline-size: 0; padding-inline: .43rem; cursor: pointer; transition: border-color var(--motion-fast), background var(--motion-fast); }
.file-picker:hover:not([data-disabled='true']) { border-color: var(--accent); background: var(--accent-soft); }
.file-picker:focus-within { outline: 2px solid var(--focus); outline-offset: 2px; }
.file-picker[data-disabled='true'] { opacity: .64; cursor: not-allowed; }
.file-picker input { position: absolute; inline-size: 1px; block-size: 1px; padding: 0; opacity: 0; }
.file-browse { display: inline-flex; align-items: center; gap: .24rem; flex: none; color: var(--accent); font-size: .76rem; }
.file-filename, .file-empty { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: .75rem; }
.file-empty { color: var(--muted); }
</style>
