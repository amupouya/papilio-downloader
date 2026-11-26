<script setup lang="ts">
import { ref, useTemplateRef, watch } from 'vue'
import { DialogContent, DialogDescription, DialogOverlay, DialogPortal, DialogRoot, DialogTitle } from 'reka-ui'
import { PhKey, PhPaperPlaneTilt, PhWarningCircle, PhX } from '@phosphor-icons/vue'
import UiButton from '../../shared/ui/UiButton.vue'
import UiTextField from '../../shared/ui/UiTextField.vue'
import type { BotCopy } from './locales'

const props = defineProps<{
  open: boolean
  copy: BotCopy
  busy: boolean
  issue?: string
  requiresRefresh: boolean
  preview?: boolean
  hasBots: boolean
}>()
const emit = defineEmits<{ close: []; submit: [token: string]; edit: []; refresh: []; restoreFocus: [] }>()
const token = ref('')
const invalid = ref(false)
const field = useTemplateRef('field')

watch(() => props.open, (open) => {
  if (!open) {
    token.value = ''
    invalid.value = false
  }
})

function requestClose(open: boolean) {
  if (!open && !props.busy) emit('close')
}

function focusToken(event: Event) {
  event.preventDefault()
  field.value?.focus()
}

function restoreFocus(event: Event) {
  event.preventDefault()
  emit('restoreFocus')
}

function submit() {
  if (props.busy || props.requiresRefresh) return
  const normalized = token.value.trim()
  invalid.value = !/^[0-9]+:[A-Za-z0-9_-]+$/.test(normalized)
  if (invalid.value) field.value?.focus()
  else emit('submit', normalized)
}
</script>

<template>
  <DialogRoot :open="open" @update:open="requestClose">
    <DialogPortal>
      <DialogOverlay class="register-overlay" />
      <DialogContent class="register-dialog" @open-auto-focus="focusToken" @close-auto-focus="restoreFocus">
        <div class="dialog-header">
          <span class="dialog-icon" aria-hidden="true"><PhPaperPlaneTilt :size="24" weight="duotone" /></span>
          <button type="button" class="control dialog-close" :aria-label="copy.close" :disabled="busy" @click="emit('close')">
            <PhX :size="18" aria-hidden="true" />
          </button>
        </div>
        <DialogTitle class="dialog-title">{{ copy.dialogTitle }}</DialogTitle>
        <DialogDescription class="dialog-description">{{ preview ? copy.previewDescription : copy.dialogDescription }}</DialogDescription>

        <form class="register-form" novalidate :aria-busy="busy" @submit.prevent="submit">
          <UiTextField
            id="bot-token" ref="field" v-model="token" :label="copy.token" type="password"
            autocomplete="off" direction="ltr" :placeholder="copy.tokenExample"
            :disabled="busy" :error="invalid ? copy.invalidFormat : undefined"
            @update:model-value="invalid = false; emit('edit')"
          >
            <template #icon><PhKey :size="19" /></template>
          </UiTextField>
          <p v-if="hasBots && !preview" class="token-note">{{ copy.replacementNote }}</p>
          <Transition name="feedback">
            <p v-if="issue" class="bot-alert" role="alert"><PhWarningCircle :size="18" aria-hidden="true" />{{ issue }}</p>
          </Transition>
          <div class="dialog-actions">
            <UiButton variant="secondary" :disabled="busy" @click="emit('close')">{{ copy.cancel }}</UiButton>
            <UiButton v-if="requiresRefresh" :busy="busy" @click="emit('refresh')">{{ copy.refresh }}</UiButton>
            <UiButton v-else type="submit" :busy="busy">{{ busy ? copy.verifying : copy.register }}</UiButton>
          </div>
        </form>
      </DialogContent>
    </DialogPortal>
  </DialogRoot>
</template>
