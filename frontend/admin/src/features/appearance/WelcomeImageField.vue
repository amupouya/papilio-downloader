<script setup lang="ts">
import { PhUploadSimple, PhX } from '@phosphor-icons/vue'
import { useTemplateRef } from 'vue'
import UiButton from '../../shared/ui/UiButton.vue'
import type { AppearanceCopy } from './locales'

defineProps<{
  copy: AppearanceCopy; name?: string; hasImage: boolean; disabled: boolean; uploadError?: string
}>()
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
  <fieldset class="welcome-image-field" :disabled="disabled">
    <legend>{{ copy.welcomeImage }}</legend>
    <input ref="input" type="file" :aria-label="copy.imageFile" accept="image/png,image/jpeg,image/webp"
      hidden @change="selectFile"
    >
    <div class="welcome-image-actions">
      <UiButton variant="secondary" :disabled="disabled" @click="input?.click()">
        <template #icon><PhUploadSimple :size="16" aria-hidden="true" /></template>
        {{ hasImage || name ? copy.replaceImage : copy.chooseImage }}
      </UiButton>
      <bdi v-if="name" class="welcome-image-name">{{ name }}</bdi>
      <span v-else-if="hasImage" class="welcome-image-name">{{ copy.currentImage }}</span>
      <button v-if="hasImage || name" type="button" class="control icon-control welcome-image-clear"
        :aria-label="copy.removeImage" :title="copy.removeImage" :disabled="disabled" @click="emit('clear')"
      ><PhX :size="15" aria-hidden="true" /></button>
    </div>
    <p v-if="uploadError" class="appearance-error" role="alert">{{ uploadError }}</p>
  </fieldset>
</template>
