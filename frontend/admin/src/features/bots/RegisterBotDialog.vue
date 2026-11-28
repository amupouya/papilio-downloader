<script setup lang="ts">
import { ref, useTemplateRef, watch } from 'vue'
import { DialogContent, DialogDescription, DialogOverlay, DialogPortal, DialogRoot, DialogTitle } from 'reka-ui'
import { PhKey, PhWarningCircle, PhX } from '@phosphor-icons/vue'
import { asciiDigits } from '../../shared/locale/digits'
import UiButton from '../../shared/ui/UiButton.vue'
import UiTextField from '../../shared/ui/UiTextField.vue'
import type { BotCopy } from './locales'

const props = defineProps<{
  open: boolean
  copy: BotCopy
  busy: boolean
  issue?: string
  requiresRefresh: boolean
  tracking: boolean
  hasBots: boolean
}>()
const emit = defineEmits<{ close: []; submit: [token: string, ownerTelegramId?: number]; edit: []; check: []; refresh: []; restoreFocus: [] }>()
const token = ref('')
const owner = ref('')
const invalid = ref(false)
const invalidOwner = ref(false)
const field = useTemplateRef('field')
const ownerField = useTemplateRef('ownerField')

watch(() => [props.open, props.tracking], ([open, tracking]) => {
  if (!open || tracking) {
    token.value = ''
    owner.value = ''
    invalid.value = false
    invalidOwner.value = false
  }
})

function requestClose(open: boolean) {
  if (!open && (!props.busy || props.tracking)) emit('close')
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
  if (props.busy || props.requiresRefresh || props.tracking) return
  const normalized = token.value.trim()
  const ownerInput = asciiDigits(owner.value).trim()
  const ownerId = ownerInput ? Number(ownerInput) : undefined
  invalidOwner.value = !!ownerInput && (!/^[1-9][0-9]*$/.test(ownerInput) || !Number.isSafeInteger(ownerId))
  invalid.value = !/^[0-9]+:[A-Za-z0-9_-]+$/.test(normalized)
  if (invalid.value) field.value?.focus()
  else if (invalidOwner.value) ownerField.value?.focus()
  else emit('submit', normalized, ownerId)
}
</script>

<template>
  <DialogRoot :open="open" @update:open="requestClose">
    <DialogPortal>
      <DialogOverlay class="dialog-overlay" />
      <DialogContent class="dialog-sheet" @open-auto-focus="focusToken" @close-auto-focus="restoreFocus">
        <header class="dialog-header">
          <div>
            <DialogTitle class="dialog-title">{{ copy.dialogTitle }}</DialogTitle>
            <DialogDescription class="dialog-description">{{ copy.dialogDescription }}</DialogDescription>
          </div>
          <button type="button" class="control icon-control dialog-close" :aria-label="copy.close" :disabled="busy && !tracking" @click="emit('close')">
            <PhX :size="18" aria-hidden="true" />
          </button>
        </header>

        <form class="register-form" novalidate :aria-busy="busy" @submit.prevent="submit">
          <UiTextField
            id="bot-token" ref="field" v-model="token" :label="copy.token" type="password"
            autocomplete="off" direction="ltr"
            :disabled="busy || tracking" :error="invalid ? copy.invalidFormat : undefined"
            @update:model-value="invalid = false; emit('edit')"
          >
            <template #icon><PhKey :size="19" /></template>
          </UiTextField>
          <UiTextField
            v-if="!tracking" id="bot-owner-id" ref="ownerField" v-model="owner" :label="copy.ownerTelegramId"
            type="text" autocomplete="off" direction="ltr" inputmode="numeric" :required="false"
            :hint="copy.ownerNote" :error="invalidOwner ? copy.invalidOwner : undefined" :disabled="busy"
            @update:model-value="invalidOwner = false; emit('edit')"
          />
          <p v-if="tracking" class="token-note" role="status">{{ copy.pendingVerification }}</p>
          <p v-else-if="hasBots" class="token-note">{{ copy.replacementNote }}</p>
          <Transition name="feedback">
            <p v-if="issue" class="bot-alert" role="alert"><PhWarningCircle :size="18" aria-hidden="true" />{{ issue }}</p>
          </Transition>
          <div class="dialog-actions">
            <UiButton v-if="!tracking" variant="secondary" :disabled="busy" @click="emit('close')">{{ copy.cancel }}</UiButton>
            <UiButton v-if="requiresRefresh" :busy="busy" @click="emit('refresh')">{{ copy.refresh }}</UiButton>
            <UiButton v-else-if="tracking" :busy="busy" @click="emit('check')">{{ copy.checkStatus }}</UiButton>
            <UiButton v-else type="submit" :busy="busy">{{ busy ? copy.submitting : copy.register }}</UiButton>
          </div>
        </form>
      </DialogContent>
    </DialogPortal>
  </DialogRoot>
</template>
