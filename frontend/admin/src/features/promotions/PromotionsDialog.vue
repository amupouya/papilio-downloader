<script setup lang="ts">
import { computed, onMounted, useTemplateRef } from 'vue'
import { DialogContent, DialogDescription, DialogOverlay, DialogPortal, DialogRoot, DialogTitle } from 'reka-ui'
import { PhArrowsClockwise, PhBroadcast, PhPause, PhPlay, PhX } from '@phosphor-icons/vue'
import type { Locale } from '../../shared/preferences'
import UiButton from '../../shared/ui/UiButton.vue'
import { usePromotionChannels } from './channels'
import type { PromotionGateway } from './contracts'
import { promotionCopy } from './locales'
import './promotions.css'

const props = defineProps<{ botId: number; botName: string; gateway: PromotionGateway; locale: Locale; open: boolean }>()
const emit = defineEmits<{ close: []; restoreFocus: [] }>()
const copy = computed(() => promotionCopy[props.locale])
const digits = computed(() => new Intl.NumberFormat(props.locale))
const heading = useTemplateRef('heading')
const { inventory, page, reading, changing, busy, issue, needsRefresh, load, toggle } = usePromotionChannels(props.botId, props.gateway)
onMounted(() => { void load() })

function requestClose(open: boolean) {
  if (!open && changing.value === undefined) emit('close')
}
</script>

<template>
  <DialogRoot :open="open" @update:open="requestClose">
    <DialogPortal>
      <DialogOverlay class="dialog-overlay" />
      <DialogContent class="dialog-sheet promotions-dialog"
        @open-auto-focus.prevent="heading?.focus()" @close-auto-focus.prevent="emit('restoreFocus')"
      >
        <header class="dialog-header">
          <div ref="heading" class="promotion-heading" tabindex="-1">
            <DialogTitle class="dialog-title">{{ copy.title }}</DialogTitle>
            <p class="promotion-bot"><bdi>{{ botName }}</bdi></p>
            <DialogDescription class="dialog-description">{{ copy.description }}</DialogDescription>
          </div>
          <button type="button" class="control icon-control dialog-close" :aria-label="copy.close"
            :disabled="changing !== undefined" @click="requestClose(false)"
          ><PhX :size="18" aria-hidden="true" /></button>
        </header>

        <p v-if="issue" class="promotion-alert" role="alert">{{ copy[issue] }}</p>
        <div v-if="issue !== 'forbidden'" class="promotion-tools">
          <p v-if="reading" class="promotion-muted" role="status">{{ copy.loading }}</p>
          <UiButton variant="secondary" :disabled="busy" @click="load()">
            <template #icon><PhArrowsClockwise :size="15" aria-hidden="true" /></template>{{ copy.refresh }}
          </UiButton>
        </div>

        <div v-if="inventory" :aria-busy="busy">
          <ul v-if="inventory.channels.length" class="promotion-list motion-enter" role="list">
            <li v-for="channel in inventory.channels" :key="channel.id" class="promotion-row">
              <span class="promotion-icon" aria-hidden="true"><PhBroadcast :size="18" /></span>
              <div class="promotion-identity">
                <strong><bdi>{{ channel.title }}</bdi></strong>
                <bdi class="promotion-muted" dir="ltr">@{{ channel.username }}</bdi>
              </div>
              <span class="promotion-status" :data-active="channel.active" aria-live="polite">
                {{ channel.active ? copy.required : copy.paused }}
              </span>
              <UiButton variant="secondary" class="promotion-toggle" :busy="changing === channel.id"
                :disabled="busy || needsRefresh" @click="toggle(channel)"
              >
                <template #icon><component :is="channel.active ? PhPause : PhPlay" :size="15" aria-hidden="true" /></template>
                {{ channel.active ? copy.pause : copy.activate }}
              </UiButton>
            </li>
          </ul>
          <p v-else-if="!reading && !issue" class="promotion-empty">{{ copy.empty }}</p>
          <footer v-if="inventory.pages > 1" class="promotion-pagination">
            <span class="promotion-muted">{{ copy.page(digits.format(page), digits.format(inventory.pages)) }}</span>
            <div>
              <UiButton variant="secondary" :disabled="busy || needsRefresh || !inventory.hasPrevious" @click="load(page - 1)">{{ copy.previous }}</UiButton>
              <UiButton variant="secondary" :disabled="busy || needsRefresh || !inventory.hasNext" @click="load(page + 1)">{{ copy.next }}</UiButton>
            </div>
          </footer>
        </div>
      </DialogContent>
    </DialogPortal>
  </DialogRoot>
</template>
