<script setup lang="ts">
import { computed, defineAsyncComponent, ref, shallowRef } from 'vue'
import { PhSignOut, PhUserCircle } from '@phosphor-icons/vue'
import type { AppearanceGateway } from '../features/appearance/contracts'
import type { BotImageGateway } from '../features/bot-images/api'
import BotsView from '../features/bots/BotsView.vue'
import type { Bot, BotGateway } from '../features/bots/contracts'
import type { PromotionGateway } from '../features/promotions/contracts'
import WebhookDialog from '../features/webhooks/WebhookDialog.vue'
import { createWebhookTracking } from '../features/webhooks/tracking'
import type { WebhookGateway } from '../features/webhooks/contracts'
import type { Locale } from '../shared/preferences'
import UiButton from '../shared/ui/UiButton.vue'

const AppearanceDialog = defineAsyncComponent(() => import('../features/appearance/AppearanceDialog.vue'))
const PromotionsDialog = defineAsyncComponent(() => import('../features/promotions/PromotionsDialog.vue'))
type BotDialog = 'webhook' | 'appearance' | 'promotions'

const props = defineProps<{
  locale: Locale
  gateway: BotGateway
  webhookGateway: WebhookGateway
  appearanceGateway: AppearanceGateway
  promotionGateway: PromotionGateway
  imageGateway: BotImageGateway
  operatorName: string
  loggingOut?: boolean
}>()
const emit = defineEmits<{ logout: [] }>()
const copy = computed(() => props.locale === 'fa'
  ? { workspace: 'محیط مدیریت', operator: 'مدیر', logout: 'خروج از حساب', loggingOut: 'در حال خروج…' }
  : { workspace: 'Workspace', operator: 'Administrator', logout: 'Sign out', loggingOut: 'Signing out…' })

const activeDialog = shallowRef<{ kind: BotDialog; bot: Bot; trigger: HTMLElement }>()
const dialogOpen = ref(false)
const webhookTracking = createWebhookTracking()

function showDialog(kind: BotDialog, bot: Bot, trigger: HTMLElement) {
  activeDialog.value = { kind, bot, trigger }
  dialogOpen.value = true
}

function restoreDialogFocus() {
  activeDialog.value?.trigger.focus()
  activeDialog.value = undefined
}
</script>

<template>
  <div class="admin-workspace">
    <div class="workspace-bar motion-enter">
      <p class="workspace-label">{{ copy.workspace }}</p>
      <div class="workspace-operator">
        <div class="operator-profile">
          <PhUserCircle :size="19" aria-hidden="true" />
          <div>
            <small>{{ copy.operator }}</small>
            <strong><bdi>{{ operatorName }}</bdi></strong>
          </div>
        </div>
        <UiButton variant="secondary" class="workspace-logout" :busy="loggingOut" @click="emit('logout')">
          <template #icon><PhSignOut :size="15" class="directional-icon" aria-hidden="true" /></template>
          {{ loggingOut ? copy.loggingOut : copy.logout }}
        </UiButton>
      </div>
    </div>
    <BotsView
      :locale="locale" :gateway="gateway"
      @manage-webhook="(bot, trigger) => showDialog('webhook', bot, trigger)"
      @manage-appearance="(bot, trigger) => showDialog('appearance', bot, trigger)"
      @manage-promotions="(bot, trigger) => showDialog('promotions', bot, trigger)"
    />
    <WebhookDialog
      v-if="activeDialog?.kind === 'webhook'" :key="activeDialog.bot.id"
      :bot-id="activeDialog.bot.id" :bot-name="activeDialog.bot.name" :open="dialogOpen"
      :locale="locale" :gateway="webhookGateway" :tracking="webhookTracking" @close="dialogOpen = false" @restore-focus="restoreDialogFocus"
    />
    <AppearanceDialog
      v-if="activeDialog?.kind === 'appearance'" :key="activeDialog.bot.id"
      :bot-id="activeDialog.bot.id" :bot-name="activeDialog.bot.name" :open="dialogOpen"
      :locale="locale" :gateway="appearanceGateway" :image-gateway="imageGateway"
      @close="dialogOpen = false" @restore-focus="restoreDialogFocus"
    />
    <PromotionsDialog
      v-if="activeDialog?.kind === 'promotions'" :key="activeDialog.bot.id"
      :bot-id="activeDialog.bot.id" :bot-name="activeDialog.bot.name" :open="dialogOpen"
      :locale="locale" :gateway="promotionGateway" :image-gateway="imageGateway"
      @close="dialogOpen = false" @restore-focus="restoreDialogFocus"
    />
  </div>
</template>

<style scoped>
.admin-workspace { max-inline-size: 76rem; margin-inline: auto; }
.workspace-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: .45rem .75rem;
  padding-block: .65rem;
  border-block-end: 1px solid var(--line);
}
.workspace-label { color: var(--muted); font-size: .8rem; font-weight: 670; }
.workspace-operator, .operator-profile { display: flex; align-items: center; gap: .45rem; }
.workspace-operator { flex-wrap: wrap; gap: .6rem; }
.operator-profile { font-size: .79rem; }
.operator-profile svg, .operator-profile small { color: var(--muted); }
.operator-profile strong { display: block; font-weight: 620; overflow-wrap: anywhere; }
.operator-profile small { display: block; font-size: .68rem; }
@media (max-width: 420px) {
  .workspace-bar { align-items: flex-start; }
  .workspace-operator { gap: .36rem; }
}
</style>
