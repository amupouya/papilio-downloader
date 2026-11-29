<script setup lang="ts">
import { defineAsyncComponent, ref, shallowRef } from 'vue'
import type { AccessGateway } from '../features/access/api'
import type { AccountGateway } from '../features/account/api'
import type { AppearanceGateway } from '../features/appearance/contracts'
import type { AuditGateway } from '../features/audit/api'
import type { Account } from '../features/auth/api'
import type { BotImageGateway } from '../features/bot-images/api'
import BotsView from '../features/bots/BotsView.vue'
import type { Bot, BotGateway } from '../features/bots/contracts'
import type { DownloadStatsGateway } from '../features/download-stats/api'
import type { DownloadsGateway } from '../features/downloads/api'
import type { LinkToolsGateway } from '../features/link-tools/api'
import type { CatalogGateway } from '../features/link-tools/search'
import type { StorageGateway } from '../features/storage/api'
import type { UsersGateway } from '../features/users/api'
import type { PromotionGateway } from '../features/promotions/contracts'
import WebhookDialog from '../features/webhooks/WebhookDialog.vue'
import { createWebhookTracking } from '../features/webhooks/tracking'
import type { WebhookGateway } from '../features/webhooks/contracts'
import type { Locale } from '../shared/preferences'
import WorkspaceNavigation from './WorkspaceNavigation.vue'
import { useWorkspaceRoute } from './workspace-route'
import '../shared/panel/panel.css'

const AppearanceDialog = defineAsyncComponent(() => import('../features/appearance/AppearanceDialog.vue'))
const PromotionsDialog = defineAsyncComponent(() => import('../features/promotions/PromotionsDialog.vue'))
const OverviewView = defineAsyncComponent(() => import('../features/overview/OverviewView.vue'))
const UsersView = defineAsyncComponent(() => import('../features/users/UsersView.vue'))
const DownloadsView = defineAsyncComponent(() => import('../features/downloads/DownloadsView.vue'))
const StatsView = defineAsyncComponent(() => import('../features/download-stats/StatsView.vue'))
const AuditView = defineAsyncComponent(() => import('../features/audit/AuditView.vue'))
const StorageView = defineAsyncComponent(() => import('../features/storage/StorageView.vue'))
const LinkToolsView = defineAsyncComponent(() => import('../features/link-tools/LinkToolsView.vue'))
const AccountView = defineAsyncComponent(() => import('../features/account/AccountView.vue'))
const AccessView = defineAsyncComponent(() => import('../features/access/AccessView.vue'))
type BotDialog = 'webhook' | 'appearance' | 'promotions'

defineProps<{
  locale: Locale
  gateway: BotGateway
  webhookGateway: WebhookGateway
  appearanceGateway: AppearanceGateway
  promotionGateway: PromotionGateway
  imageGateway: BotImageGateway
  usersGateway: UsersGateway
  downloadsGateway: DownloadsGateway
  downloadStatsGateway: DownloadStatsGateway
  auditGateway: AuditGateway
  storageGateway: StorageGateway
  linkToolsGateway: LinkToolsGateway
  catalogGateway: CatalogGateway
  accountGateway: AccountGateway
  accessGateway: AccessGateway
  operatorName: string
  loggingOut?: boolean
}>()
const emit = defineEmits<{ logout: []; profile: [account: Account]; sessionRevoked: [] }>()
const route = useWorkspaceRoute()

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
    <WorkspaceNavigation :locale="locale" :section="route.section" :operator-name="operatorName"
      :logging-out="loggingOut" @logout="emit('logout')" />
    <div class="workspace-content">
      <OverviewView v-if="route.section === 'overview'" :locale="locale" :users="usersGateway" :downloads="downloadStatsGateway" />
      <UsersView v-else-if="route.section === 'users'" :locale="locale" :gateway="usersGateway" />
      <DownloadsView v-else-if="route.section === 'downloads'" :key="route.profileId ?? 'downloads'"
        :locale="locale" :gateway="downloadsGateway" :users="usersGateway" :profile-id="route.profileId" />
      <StatsView v-else-if="route.section === 'stats'" :locale="locale" :gateway="downloadStatsGateway" />
      <AuditView v-else-if="route.section === 'audit'" :locale="locale" :gateway="auditGateway" />
      <StorageView v-else-if="route.section === 'storage'" :key="route.fileId ?? 'storage'" :locale="locale" :gateway="storageGateway" :file-id="route.fileId" />
      <LinkToolsView v-else-if="route.section === 'tools'" :locale="locale" :gateway="linkToolsGateway" :catalog="catalogGateway" />
      <AccountView v-else-if="route.section === 'account'" :locale="locale" :gateway="accountGateway" @profile="emit('profile', $event)" @revoked="emit('sessionRevoked')" />
      <AccessView v-else-if="route.section === 'access'" :locale="locale" :gateway="accessGateway" />
      <BotsView v-else :locale="locale" :gateway="gateway"
        @manage-webhook="(bot, trigger) => showDialog('webhook', bot, trigger)"
        @manage-appearance="(bot, trigger) => showDialog('appearance', bot, trigger)"
        @manage-promotions="(bot, trigger) => showDialog('promotions', bot, trigger)"
      />
    </div>
    <WebhookDialog
      v-if="activeDialog?.kind === 'webhook'" :key="activeDialog.bot.id"
      :bot-id="activeDialog.bot.id" :bot-name="activeDialog.bot.name" :open="dialogOpen"
      :locale="locale" :gateway="webhookGateway" :tracking="webhookTracking" @close="dialogOpen = false" @restore-focus="restoreDialogFocus"
    />
    <AppearanceDialog
      v-if="activeDialog?.kind === 'appearance'" :key="activeDialog.bot.id"
      :bot-id="activeDialog.bot.id" :bot-name="activeDialog.bot.name" :open="dialogOpen"
      :bot-username="activeDialog.bot.username" :locale="locale" :gateway="appearanceGateway" :image-gateway="imageGateway"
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
.admin-workspace { display: grid; grid-template-columns: 12.5rem minmax(0, 1fr); }
.workspace-content { min-inline-size: 0; inline-size: 100%; max-inline-size: 84rem; margin-inline: auto; padding-inline: clamp(.8rem, 2.7vw, 2rem); }
@media (max-width: 760px) {
  .admin-workspace { grid-template-columns: minmax(0, 1fr); }
}
</style>
