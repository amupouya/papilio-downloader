<script setup lang="ts">
import { computed, nextTick, onMounted, ref, useTemplateRef, watch } from 'vue'
import { DialogContent, DialogDescription, DialogOverlay, DialogPortal, DialogRoot, DialogTitle } from 'reka-ui'
import { PhArrowsClockwise, PhPencilSimple, PhTrash, PhX } from '@phosphor-icons/vue'
import type { Locale } from '../../shared/preferences'
import UiButton from '../../shared/ui/UiButton.vue'
import CopyValue from '../../shared/ui/CopyValue.vue'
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
const { observation, issue, notice, pending, reading, writing, refresh, save, saveExternal, remove } =
  useWebhookManagement(props.botId, props.gateway, props.tracking)
const externalCopy = computed(() => props.locale === 'fa' ? {
  mode: 'مقصد خارجی', url: 'نشانی کامل وب‌هوک', key: 'رمز مشترک وب‌هوک', updates: 'نوع به‌روزرسانی (جداشده با ویرگول)',
  invalid: 'نشانی HTTPS، رمز و دست‌کم یک نوع به‌روزرسانی معتبر وارد کن.', operation: 'کپی شناسهٔ عملیات',
} : {
  mode: 'External destination', url: 'Full webhook URL', key: 'Webhook shared secret', updates: 'Allowed update types (comma-separated)',
  invalid: 'Enter an HTTPS URL, a valid secret, and at least one update type.', operation: 'Copy operation ID',
})
const baseUrl = ref('')
const external = ref(false)
const secret = ref('')
const allowed = ref('message, callback_query')
const invalid = ref(false)
const editing = ref<'replace' | 'remove' | null>(null)
const field = useTemplateRef('field')
const heading = useTemplateRef<HTMLElement>('heading')
const removalNote = useTemplateRef<HTMLElement>('removalNote')
const replaceTrigger = useTemplateRef('replaceTrigger')
const removeTrigger = useTemplateRef('removeTrigger')

onMounted(refresh)
watch(observation, value => {
  if (!value && editing.value === 'replace') editing.value = null
})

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
  const updates = allowed.value.split(/[\s,،]+/).filter(Boolean)
  invalid.value = !isPlainHttps(address) || (external.value && (!/^[A-Za-z0-9_-]{1,256}$/.test(secret.value) || !updates.length))
  if (invalid.value) {
    field.value?.focus()
    return
  }
  const finished = external.value
    ? await saveExternal({ url: address, secret_token: secret.value, allowed_updates: updates })
    : await save(address)
  secret.value = ''
  if (finished) {
    baseUrl.value = ''
    editing.value = null
    heading.value?.focus()
  }
}

async function focusDestination() {
  editing.value = 'replace'
  await nextTick()
  field.value?.focus()
}

async function focusConfirmation() {
  editing.value = 'remove'
  await nextTick()
  removalNote.value?.focus()
}

async function cancelEdit() {
  const previous = editing.value
  editing.value = null
  baseUrl.value = ''
  secret.value = ''
  invalid.value = false
  await nextTick()
  const trigger = previous === 'replace' ? replaceTrigger : removeTrigger
  trigger.value?.focus()
}

async function finishRemoval() {
  editing.value = null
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
        <p v-if="pending" class="webhook-muted" role="status">{{ copy.queuedChange }} <CopyValue :value="pending.id" :locale="locale" :label="externalCopy.operation" /></p>
        <p v-if="issue" class="webhook-alert" role="alert">{{ copy[issue] }}</p>
        <div class="webhook-summary" :aria-busy="reading">
          <div class="webhook-summary-head">
            <h3>{{ copy.status }}</h3>
            <button type="button" class="control icon-control webhook-refresh" :aria-label="copy.refresh" :title="copy.refresh"
              :disabled="reading || writing || editing !== null" @click="refresh"
            >
              <PhArrowsClockwise :class="{ 'webhook-spinning': reading }" :size="16" aria-hidden="true" />
            </button>
          </div>
          <WebhookStatus v-if="observation" :observation="observation" :copy="copy" :locale="locale" />
          <p v-else class="webhook-muted" role="status">{{ reading ? copy.checking : copy.statusUnknown }}</p>
        </div>

        <div v-if="observation?.registered && !editing && !pending" class="webhook-actions">
          <UiButton ref="removeTrigger" variant="secondary" class="webhook-remove" :disabled="writing || reading" @click="focusConfirmation">
            <template #icon><PhTrash :size="15" aria-hidden="true" /></template>{{ copy.remove }}
          </UiButton>
          <UiButton ref="replaceTrigger" variant="secondary" :disabled="writing || reading" @click="focusDestination">
            <template #icon><PhPencilSimple :size="15" aria-hidden="true" /></template>{{ copy.editDestination }}
          </UiButton>
        </div>
        <form v-if="observation && !pending && (!observation.registered || editing === 'replace')" class="webhook-form motion-enter" novalidate @submit.prevent="submit">
          <label class="webhook-external"><input v-model="external" type="checkbox" :disabled="writing || reading" @change="invalid = false; secret = ''" /> {{ externalCopy.mode }}</label>
          <UiTextField
            id="webhook-base-url" ref="field" v-model="baseUrl" type="url" direction="ltr" autocomplete="off"
            :label="external ? externalCopy.url : copy.baseUrl" :hint="external ? undefined : copy.baseUrlHint"
            :error="invalid ? external ? externalCopy.invalid : copy.formatError : undefined"
            :disabled="writing || reading" @update:model-value="invalid = false"
          />
          <template v-if="external">
            <UiTextField id="webhook-external-key" v-model="secret" type="password" autocomplete="off" direction="ltr" :label="externalCopy.key" :disabled="writing || reading" />
            <UiTextField id="webhook-external-updates" v-model="allowed" type="text" autocomplete="off" direction="ltr" :label="externalCopy.updates" :disabled="writing || reading" />
          </template>
          <div class="webhook-actions">
            <UiButton v-if="editing === 'replace'" variant="secondary" :disabled="writing || reading" @click="cancelEdit">{{ copy.cancel }}</UiButton>
            <UiButton type="submit" :busy="writing" :disabled="reading">
              {{ observation.registered ? copy.replace : copy.register }}
            </UiButton>
          </div>
        </form>
        <section v-if="editing === 'remove'" class="webhook-confirm motion-enter">
          <p ref="removalNote" tabindex="-1">{{ copy.removalNote }}</p>
          <div class="webhook-actions">
            <UiButton variant="secondary" @click="cancelEdit">{{ copy.cancel }}</UiButton>
            <UiButton variant="secondary" class="webhook-remove" @click="finishRemoval">{{ copy.confirmRemoval }}</UiButton>
          </div>
        </section>
      </DialogContent>
    </DialogPortal>
  </DialogRoot>
</template>

<style scoped>
.webhook-external { font-size: .8rem; color: var(--muted); display: inline-flex; align-items: center; gap: .3rem; }
.webhook-external input { accent-color: var(--accent); }
</style>
