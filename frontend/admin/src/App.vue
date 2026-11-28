<script setup lang="ts">
import SiteFrame from './app/SiteFrame.vue'
import WorkspaceView from './app/WorkspaceView.vue'
import { createAccessGateway } from './features/access/api'
import { createAccountGateway } from './features/account/api'
import { createAppearanceGateway } from './features/appearance/api'
import { createAuditGateway } from './features/audit/api'
import AuthView from './features/auth/AuthView.vue'
import { useAdminSession } from './features/auth/session'
import { createBotImageGateway } from './features/bot-images/api'
import { createBotGateway } from './features/bots/api'
import { createDownloadStatsGateway } from './features/download-stats/api'
import { createDownloadsGateway } from './features/downloads/api'
import { createLinkToolsGateway } from './features/link-tools/api'
import { createCatalogGateway } from './features/link-tools/search'
import { createPromotionGateway } from './features/promotions/api'
import { createStorageGateway } from './features/storage/api'
import { createUsersGateway } from './features/users/api'
import { createWebhookGateway } from './features/webhooks/api'

const { account, authorizedRequest, authorizedPreview, authorizedTransfer, busy, clearIssue, clearSession, issue, login, logout, logoutUnconfirmed } = useAdminSession()
const botGateway = createBotGateway(authorizedRequest)
const webhookGateway = createWebhookGateway(authorizedRequest)
const appearanceGateway = createAppearanceGateway(authorizedRequest, authorizedPreview)
const imageGateway = createBotImageGateway(authorizedRequest, authorizedPreview)
const promotionGateway = createPromotionGateway(authorizedRequest)
const usersGateway = createUsersGateway(authorizedRequest)
const downloadsGateway = createDownloadsGateway(authorizedRequest)
const downloadStatsGateway = createDownloadStatsGateway(authorizedRequest)
const auditGateway = createAuditGateway(authorizedRequest)
const storageGateway = createStorageGateway(authorizedRequest, authorizedTransfer)
const linkToolsGateway = createLinkToolsGateway(authorizedRequest)
const catalogGateway = createCatalogGateway(authorizedRequest)
const accountGateway = createAccountGateway(authorizedRequest)
const accessGateway = createAccessGateway(authorizedRequest)
</script>

<template>
  <SiteFrame v-slot="{ locale }" :workspace="Boolean(account)">
    <Transition name="feedback" mode="out-in">
      <WorkspaceView
        v-if="account" :locale="locale" :gateway="botGateway" :webhook-gateway="webhookGateway"
        :appearance-gateway="appearanceGateway" :promotion-gateway="promotionGateway" :image-gateway="imageGateway"
        :users-gateway="usersGateway" :downloads-gateway="downloadsGateway" :download-stats-gateway="downloadStatsGateway"
        :audit-gateway="auditGateway" :storage-gateway="storageGateway" :link-tools-gateway="linkToolsGateway" :catalog-gateway="catalogGateway" :account-gateway="accountGateway"
        :access-gateway="accessGateway"
        :operator-name="account.firstName + ' ' + account.lastName"
        :logging-out="busy" @logout="logout" @profile="account = $event" @session-revoked="clearSession"
      />
      <AuthView
        v-else :locale="locale" :busy="busy" :issue="issue" :logout-unconfirmed="logoutUnconfirmed"
        @submit="login" @edit="clearIssue"
      />
    </Transition>
  </SiteFrame>
</template>
