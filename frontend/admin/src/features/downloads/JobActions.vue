<script setup lang="ts">
import { computed, onBeforeUnmount, ref, shallowRef } from 'vue'
import { PhKey, PhPaperPlaneRight } from '@phosphor-icons/vue'
import { AdminHttpError } from '../../shared/http/admin'
import type { Locale } from '../../shared/preferences'
import CopyValue from '../../shared/ui/CopyValue.vue'
import UiButton from '../../shared/ui/UiButton.vue'
import type { DownloadsGateway } from './api'

const props = defineProps<{ gateway: DownloadsGateway; profileId: number; jobId: number; ready: boolean; locale: Locale }>()
const emit = defineEmits<{ forwarded: [] }>()
const copy = computed(() => props.locale === 'fa' ? {
  forward: 'ارسال دوباره به صف', grant: 'ساخت دسترسی موقت پیشرفت', copy: 'کپی توکن پیشرفت',
  queued: 'ارسال به صف پذیرفته شد.', expired: 'انقضا', conflict: 'درخواست دیگر آمادهٔ صف نیست.',
  failed: 'عملیات تأیید نشد.', forbidden: 'دسترسی این عملیات را نداری.', clear: 'پنهان‌کردن توکن',
} : {
  forward: 'Forward to queue', grant: 'Create temporary progress access', copy: 'Copy progress token',
  queued: 'Forwarding to the queue was accepted.', expired: 'Expires', conflict: 'The request is no longer ready for the queue.',
  failed: 'The operation could not be confirmed.', forbidden: 'You do not have access to this operation.', clear: 'Hide token',
})
const busy = ref<'forward' | 'grant'>()
const status = ref<'queued' | 'conflict' | 'failed' | 'forbidden'>()
const grant = shallowRef<Awaited<ReturnType<DownloadsGateway['progressAccess']>>>()
const dates = computed(() => new Intl.DateTimeFormat(props.locale, { dateStyle: 'medium', timeStyle: 'short' }))
const controller = new AbortController()
onBeforeUnmount(() => controller.abort())

async function act(operation: 'forward' | 'grant') {
  busy.value = operation
  status.value = undefined
  try {
    if (operation === 'grant') grant.value = await props.gateway.progressAccess(props.profileId, props.jobId, controller.signal)
    else {
      await props.gateway.forward(props.profileId, props.jobId, controller.signal)
      status.value = 'queued'
      emit('forwarded')
    }
  } catch (error) {
    if (!controller.signal.aborted) {
      const code = error instanceof AdminHttpError ? error.status : undefined
      status.value = code === 403 ? 'forbidden' : code === 409 ? 'conflict' : 'failed'
    }
  } finally { busy.value = undefined }
}
</script>
<template>
  <div class="manual-job-actions">
    <UiButton v-if="ready" variant="secondary" :busy="busy === 'forward'" :disabled="!!busy" @click="act('forward')">
      <template #icon><PhPaperPlaneRight :size="14" aria-hidden="true" /></template>{{ copy.forward }}
    </UiButton>
    <UiButton variant="secondary" :busy="busy === 'grant'" :disabled="!!busy" @click="act('grant')">
      <template #icon><PhKey :size="14" aria-hidden="true" /></template>{{ copy.grant }}
    </UiButton>
    <p v-if="status" :role="status === 'queued' ? 'status' : 'alert'" class="panel-muted">{{ copy[status] }}</p>
    <div v-if="grant" class="manual-job-grant motion-enter">
      <p class="panel-muted">{{ copy.expired }} · <time :datetime="grant.expires">{{ dates.format(new Date(grant.expires)) }}</time></p>
      <CopyValue :locale="locale" :value="grant.token" :label="copy.copy" />
      <UiButton variant="secondary" @click="grant = undefined">{{ copy.clear }}</UiButton>
    </div>
  </div>
</template>
<style scoped>
.manual-job-actions { display: flex; flex-wrap: wrap; align-items: center; gap: .45rem; }
.manual-job-grant { flex: 1 0 100%; min-inline-size: 0; padding: .5rem; border-radius: 6px; background: var(--field); }
.manual-job-grant .copy-value { display: flex; font-size: .72rem; overflow-wrap: anywhere; margin-block: .3rem; }
</style>
