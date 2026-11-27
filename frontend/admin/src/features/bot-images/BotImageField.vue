<script setup lang="ts">
import { PhUploadSimple, PhX } from '@phosphor-icons/vue'
import { computed, useTemplateRef } from 'vue'
import type { Locale } from '../../shared/preferences'
import UiButton from '../../shared/ui/UiButton.vue'
import { botImageCopy } from './locales'
import './field.css'

const props = defineProps<{
  locale: Locale; title: string; inputLabel: string; name?: string
  hasImage: boolean; disabled: boolean; uploadError?: string
}>()
const copy = computed(() => botImageCopy[props.locale])
const emit = defineEmits<{ choose: [file: File]; clear: [] }>()
const input = useTemplateRef('input')

function selectFile(event: Event) {
  const picker = event.target as HTMLInputElement
  const file = picker.files?.[0]
  if (file) emit('choose', file)
  picker.value = ''
}
</script>

<template>
  <fieldset class="bot-image-field" :disabled="disabled">
    <legend>{{ title }}</legend>
    <input ref="input" type="file" :aria-label="inputLabel" accept="image/png,image/jpeg,image/webp"
      hidden @change="selectFile"
    >
    <div class="bot-image-actions">
      <UiButton variant="secondary" :disabled="disabled" @click="input?.click()">
        <template #icon><PhUploadSimple :size="16" aria-hidden="true" /></template>
        {{ hasImage || name ? copy.replaceImage : copy.chooseImage }}
      </UiButton>
      <bdi v-if="name" class="bot-image-name">{{ name }}</bdi>
      <span v-else-if="hasImage" class="bot-image-name">{{ copy.currentImage }}</span>
      <button v-if="hasImage || name" type="button" class="control icon-control bot-image-clear"
        :aria-label="copy.removeImage" :title="copy.removeImage" :disabled="disabled" @click="emit('clear')"
      ><PhX :size="15" aria-hidden="true" /></button>
    </div>
    <p v-if="uploadError" class="bot-image-error" role="alert">{{ uploadError }}</p>
  </fieldset>
</template>
