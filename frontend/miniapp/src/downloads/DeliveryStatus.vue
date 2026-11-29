<script setup lang="ts">
import { computed } from 'vue'
import { PhCheckCircle, PhClock, PhWarningCircle } from '@phosphor-icons/vue'
import type { Locale } from '../appearance/branding'
import type { MiniAppCopy } from '../ui/copy'
import type { Delivery, Progress } from './contracts'

const props = defineProps<{ copy: MiniAppCopy; locale: Locale; delivery: Delivery; progress?: Progress; rejected: number; cancelled: boolean; busy: boolean }>()
const emit = defineEmits<{ cancel: [] }>()
const elapsed = computed(() => props.progress?.complete_in)
const number = computed(() => new Intl.NumberFormat(props.locale))
</script>

<template>
  <section class="delivery-status" :aria-label="copy.downloadStatus" aria-live="polite">
    <PhCheckCircle v-if="delivery.status === 'sent'" :size="21" weight="fill" aria-hidden="true" />
    <PhClock v-else-if="delivery.status === 'waiting' || delivery.status === 'sending'" :size="21" aria-hidden="true" />
    <PhWarningCircle v-else :size="21" aria-hidden="true" />
    <div>
      <strong>{{ cancelled ? copy.cancelled : copy.status[delivery.status] }}</strong>
      <progress v-if="!cancelled && delivery.total" :aria-label="copy.count" :max="delivery.total" :value="delivery.ready" />
      <p v-if="!cancelled && delivery.total">{{ number.format(delivery.ready) }} / {{ number.format(delivery.total) }} {{ copy.count }}</p>
      <p v-if="!cancelled && elapsed != null">{{ number.format(elapsed) }} {{ copy.eta }}</p>
      <p v-else-if="!cancelled && progress?.position != null">{{ copy.queued }} · {{ number.format(progress.position) }}</p>
      <button v-if="!cancelled && progress?.status === 'ready'" class="quiet cancel-download" type="button"
        :disabled="busy" @click="emit('cancel')">{{ copy.cancel }}</button>
      <p v-if="rejected">{{ number.format(rejected) }} {{ copy.rejected }}</p>
    </div>
  </section>
</template>
