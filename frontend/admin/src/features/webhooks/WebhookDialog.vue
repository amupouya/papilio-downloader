<script setup lang="ts">
import { computed, nextTick, onMounted, ref, useTemplateRef } from 'vue'
import { DialogContent, DialogDescription, DialogOverlay, DialogPortal, DialogRoot, DialogTitle } from 'reka-ui'
import { PhArrowsClockwise, PhLink, PhX } from '@phosphor-icons/vue'
import type { Locale } from '../../shared/preferences'
import UiButton from '../../shared/ui/UiButton.vue'
import UiTextField from '../../shared/ui/UiTextField.vue'
import type { WebhookGateway } from './contracts'
import { webhookCopy } from './locales'
import type { WebhookTracking } from './tracking'
import { useWebhookManagement } from './management'
import WebhookStatus from './WebhookStatus.vue'
import './webhooks.css'

const props = defineProps<{
  botId: number
  botName: string
  gateway: WebhookGateway
  tracking: WebhookTracking
  locale: Locale
  open: boolean
}>()
const emit = defineEmits<{ close: []; restoreFocus: [] }>()
const copy = computed(() => webhookCopy[props.locale])
const { observation, issue, notice, pending, reading, writing, refresh, save, remove } =
  useWebhookManagement(props.botId, props.gateway, props.tracking)
const baseUrl = ref('')
const invalid = ref(false)
const confirming = ref(false)
const field = useTemplateRef('field')
const heading = useTemplateRef<HTMLElement>('heading')
const removalNote = useTemplateRef<HTMLElement>('removalNote')

onMounted(refresh)

function focusHeading(event: Event) {
  event.preventDefault()
  heading.value?.focus()
}

function restoreFocus(event: Event) {
  event.preventDefault()
  emit('restoreFocus')
}

function requestClose(open: boolean) {
  if (!open && !writing.value) emit('close')
}

function isPlainHttps(address: string) {
  try {
    const url = new URL(address)
    return /^https:\/\//i.test(address) && !url.username && !url.password && !/[?#\s]/.test(address)
  } catch {
    return false
  }
}

async function submit() {
  const address = baseUrl.value.trim()
  invalid.value = !isPlainHttps(address)
  if (invalid.value) field.value?.focus()
  else if (await save(address)) baseUrl.value = ''
}

async function focusConfirmation() {
  confirming.value = true
  await nextTick()
  removalNote.value?.focus()
}

async function cancelRemoval() {
  confirming.value = false
  await nextTick()
  field.value?.focus()
}

async function finishRemoval() {
  confirming.value = false
  heading.value?.focus()
  await remove()
}
</script>

<template>
  <DialogRoot :open="open" @update:open="requestClose">
    <DialogPortal>
      <DialogOverlay class="dialog-overlay" />
      <DialogContent class="dialog-sheet webhook-dialog" @open-auto-focus="focusHeading" @close-auto-focus="restoreFocus">
        <header class="dialog-header">
          <div ref="heading" class="webhook-heading" tabindex="-1">
            <DialogTitle class="dialog-title">{{ copy.title }}</DialogTitle>
            <p class="webhook-bot"><bdi>{{ botName }}</bdi></p>
            <DialogDescription class="dialog-description">{{ copy.description }}</DialogDescription>
          </div>
          <button type="button" class="control icon-control dialog-close" :aria-label="copy.close" :disabled="writing" @click="emit('close')">
            <PhX :size="18" aria-hidden="true" />
          </button>
        </header>

        <p v-if="notice" class="webhook-notice" role="status">{{ copy[notice] }}</p>
        <p v-if="pending" class="webhook-muted" role="status">{{ copy.queuedChange }}</p>
        <p v-if="issue" class="webhook-alert" role="alert">{{ copy[issue] }}</p>
        <div class="webhook-summary">
          <p v-if="reading" class="webhook-muted" role="status">{{ copy.checking }}</p>
          <WebhookStatus v-else-if="observation" :observation="observation" :copy="copy" :locale="locale" />
          <UiButton variant="secondary" class="webhook-refresh" :busy="reading" :disabled="writing || confirming" @click="refresh">
            <template #icon><PhArrowsClockwise :size="17" aria-hidden="true" /></template>
            {{ copy.refresh }}
          </UiButton>
        </div>

        <form v-if="observation && !confirming && !pending" class="webhook-form" novalidate @submit.prevent="submit">
          <UiTextField
            id="webhook-base-url" ref="field" v-model="baseUrl" type="url" direction="ltr" autocomplete="off"
            :label="copy.baseUrl" :hint="copy.baseUrlHint" :error="invalid ? copy.formatError : undefined"
            :disabled="writing || reading" @update:model-value="invalid = false"
          >
            <template #icon><PhLink :size="19" /></template>
          </UiTextField>
          <div class="webhook-actions">
            <UiButton
              v-if="observation.registered" variant="secondary" class="webhook-remove"
              :disabled="writing || reading" @click="focusConfirmation"
            >{{ copy.remove }}</UiButton>
            <UiButton type="submit" :busy="writing" :disabled="reading">
              {{ observation.registered ? copy.replace : copy.register }}
            </UiButton>
          </div>
        </form>
        <section v-if="confirming" class="webhook-confirm motion-enter">
          <p ref="removalNote" tabindex="-1">{{ copy.removalNote }}</p>
          <div class="webhook-actions">
            <UiButton variant="secondary" @click="cancelRemoval">{{ copy.cancel }}</UiButton>
            <UiButton variant="secondary" class="webhook-remove" @click="finishRemoval">{{ copy.confirmRemoval }}</UiButton>
          </div>
        </section>
      </DialogContent>
    </DialogPortal>
  </DialogRoot>
</template>
