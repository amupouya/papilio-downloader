<script setup lang="ts">
import { computed } from 'vue'
import { PhPaperPlaneTilt } from '@phosphor-icons/vue'
import type { Locale } from '../../shared/preferences'
import type { Bot } from './contracts'
import type { BotCopy } from './locales'

const props = defineProps<{ bots: readonly Bot[]; copy: BotCopy; locale: Locale }>()
const dates = computed(() => new Intl.DateTimeFormat(props.locale, { dateStyle: 'medium', timeStyle: 'short' }))

function status(bot: Bot) {
  if (bot.connected === true) return 'connected'
  if (bot.connected === false) return 'disconnected'
  return 'unknown'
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
            <bdi class="bot-id" dir="ltr">{{ bot.telegramId }}</bdi>
          </td>
          <td class="bot-cell-status" role="cell"><span class="bot-status" :data-status="status(bot)"><span></span>{{ copy[status(bot)] }}</span></td>
          <td class="bot-cell-time" role="cell">
            <span class="bot-mobile-label" aria-hidden="true">{{ copy.checkedAt }}</span>
            <time :datetime="bot.checkedAt">{{ dates.format(new Date(bot.checkedAt)) }}</time>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
