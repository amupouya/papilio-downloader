<script setup lang="ts">
import { computed } from 'vue'
import { PhCheckCircle, PhCircleDashed } from '@phosphor-icons/vue'
import type { Locale } from '../../shared/preferences'
import type { WebhookObservation } from './contracts'
import type { WebhookCopy } from './locales'

const props = defineProps<{ observation: WebhookObservation; copy: WebhookCopy; locale: Locale }>()
const numbers = computed(() => new Intl.NumberFormat(props.locale))
const dates = computed(() => new Intl.DateTimeFormat(props.locale, { dateStyle: 'medium', timeStyle: 'short' }))
</script>

<template>
  <div class="webhook-observation">
    <p class="webhook-state" :data-registered="observation.registered">
      <component :is="observation.registered ? PhCheckCircle : PhCircleDashed" :size="18" aria-hidden="true" />
      {{ observation.registered ? copy.registered : copy.notRegistered }}
    </p>
    <dl class="webhook-facts">
      <div v-if="observation.host">
        <dt>{{ copy.host }}</dt>
        <dd><bdi dir="ltr">{{ observation.host }}</bdi></dd>
      </div>
      <div>
        <dt>{{ copy.pending }}</dt>
        <dd>{{ numbers.format(observation.pendingUpdates) }}</dd>
      </div>
      <div v-if="observation.lastErrorAt">
        <dt>{{ copy.lastError }}</dt>
        <dd><time :datetime="observation.lastErrorAt">{{ dates.format(new Date(observation.lastErrorAt)) }}</time></dd>
      </div>
    </dl>
    <details v-if="observation.maxConnections !== null || observation.allowedUpdates?.length" class="webhook-details">
      <summary>{{ copy.details }}</summary>
      <dl class="webhook-facts">
        <div v-if="observation.maxConnections !== null">
          <dt>{{ copy.maxConnections }}</dt>
          <dd>{{ numbers.format(observation.maxConnections) }}</dd>
        </div>
        <div v-if="observation.allowedUpdates?.length">
          <dt>{{ copy.allowedUpdates }}</dt>
          <dd><bdi dir="ltr">{{ observation.allowedUpdates.join(', ') }}</bdi></dd>
        </div>
      </dl>
    </details>
  </div>
</template>
