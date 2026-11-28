<script setup lang="ts">
import { computed } from 'vue'
import { PhBroadcast, PhLink, PhPaintBrush, PhPaperPlaneTilt } from '@phosphor-icons/vue'
import type { Locale } from '../../shared/preferences'
import CopyValue from '../../shared/ui/CopyValue.vue'
import UiButton from '../../shared/ui/UiButton.vue'
import type { Bot } from './contracts'
import type { BotCopy } from './locales'

const props = defineProps<{ bots: readonly Bot[]; copy: BotCopy; locale: Locale }>()
const emit = defineEmits<{
  manageWebhook: [bot: Bot, trigger: HTMLElement]
  manageAppearance: [bot: Bot, trigger: HTMLElement]
  managePromotions: [bot: Bot, trigger: HTMLElement]
}>()
const dates = computed(() => new Intl.DateTimeFormat(props.locale, { dateStyle: 'medium', timeStyle: 'short' }))

function status(bot: Bot) {
  if (bot.connected === true) return 'connected'
  if (bot.connected === false) return 'disconnected'
  return 'unknown'
}

function manage(action: 'manageWebhook' | 'manageAppearance' | 'managePromotions', bot: Bot, event: MouseEvent) {
  const trigger = event.currentTarget
  if (trigger instanceof HTMLElement) {
    if (action === 'manageWebhook') emit('manageWebhook', bot, trigger)
    else if (action === 'manageAppearance') emit('manageAppearance', bot, trigger)
    else emit('managePromotions', bot, trigger)
  }
}
</script>

<template>
  <div class="bot-table-scroll motion-enter" role="region" :aria-label="copy.inventory" tabindex="0">
    <table class="bot-table" role="table" :aria-label="copy.inventory">
      <thead role="rowgroup">
        <tr role="row">
          <th scope="col" role="columnheader">{{ copy.bot }}</th>
          <th scope="col" role="columnheader">{{ copy.telegramId }}</th>
          <th scope="col" role="columnheader">{{ copy.status }}</th>
          <th scope="col" role="columnheader">{{ copy.checkedAt }}</th>
          <th scope="col" role="columnheader">{{ copy.actions }}</th>
        </tr>
      </thead>
      <tbody role="rowgroup">
        <tr v-for="bot in bots" :key="bot.id" role="row">
          <td class="bot-cell-identity" role="cell">
            <div class="bot-identity">
              <span class="bot-avatar" aria-hidden="true"><PhPaperPlaneTilt :size="19" weight="duotone" /></span>
              <div>
                <strong><bdi>{{ bot.name }}</bdi></strong>
                <small v-if="bot.username"><bdi dir="ltr">@{{ bot.username }}</bdi></small>
                <small v-else>{{ copy.noUsername }}</small>
              </div>
            </div>
          </td>
          <td class="bot-cell-id" role="cell">
            <span class="bot-mobile-label" aria-hidden="true">{{ copy.telegramId }}</span>
            <CopyValue :value="bot.telegramId" :locale="locale" :label="locale === 'fa' ? 'کپی شناسهٔ بات تلگرام' : 'Copy Telegram bot ID'" />
          </td>
          <td class="bot-cell-status" role="cell"><span class="bot-status" :data-status="status(bot)"><span></span>{{ copy[status(bot)] }}</span></td>
          <td class="bot-cell-time" role="cell">
            <span class="bot-mobile-label" aria-hidden="true">{{ copy.checkedAt }}</span>
            <time :datetime="bot.checkedAt">{{ dates.format(new Date(bot.checkedAt)) }}</time>
          </td>
          <td class="bot-cell-actions" role="cell">
            <div class="bot-row-actions">
              <UiButton variant="secondary" class="bot-row-button" :aria-label="copy.appearanceFor(bot.name)" aria-haspopup="dialog"
                @click="manage('manageAppearance', bot, $event)"
              >
                <template #icon><PhPaintBrush :size="16" aria-hidden="true" /></template>
                {{ copy.appearance }}
              </UiButton>
              <UiButton variant="secondary" class="bot-row-button" :aria-label="copy.webhookFor(bot.name)" aria-haspopup="dialog"
                @click="manage('manageWebhook', bot, $event)"
              >
                <template #icon><PhLink :size="16" aria-hidden="true" /></template>
                {{ copy.webhook }}
              </UiButton>
              <UiButton variant="secondary" class="bot-row-button" :aria-label="copy.promotionsFor(bot.name)" aria-haspopup="dialog"
                @click="manage('managePromotions', bot, $event)"
              >
                <template #icon><PhBroadcast :size="16" aria-hidden="true" /></template>
                {{ copy.promotions }}
              </UiButton>
            </div>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
