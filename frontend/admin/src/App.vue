<script setup lang="ts">
import SiteFrame from './app/SiteFrame.vue'
import WorkspaceView from './app/WorkspaceView.vue'
import { createAppearanceGateway } from './features/appearance/api'
import AuthView from './features/auth/AuthView.vue'
import { useAdminSession } from './features/auth/session'
import { createBotImageGateway } from './features/bot-images/api'
import { createBotGateway } from './features/bots/api'
import { createDownloadStatsGateway } from './features/download-stats/api'
import { createDownloadsGateway } from './features/downloads/api'
import { createPromotionGateway } from './features/promotions/api'
import { createUsersGateway } from './features/users/api'
import { createWebhookGateway } from './features/webhooks/api'

const { account, authorizedRequest, authorizedPreview, busy, clearIssue, issue, login, logout, logoutUnconfirmed } = useAdminSession()
const botGateway = createBotGateway(authorizedRequest)
const webhookGateway = createWebhookGateway(authorizedRequest)
const appearanceGateway = createAppearanceGateway(authorizedRequest, authorizedPreview)
const imageGateway = createBotImageGateway(authorizedRequest, authorizedPreview)
const promotionGateway = createPromotionGateway(authorizedRequest)
const usersGateway = createUsersGateway(authorizedRequest)
const downloadsGateway = createDownloadsGateway(authorizedRequest)
const downloadStatsGateway = createDownloadStatsGateway(authorizedRequest)
</script>

<template>
  <SiteFrame v-slot="{ locale }" :workspace="Boolean(account)">
    <Transition name="feedback" mode="out-in">
      <WorkspaceView
        v-if="account" :locale="locale" :gateway="botGateway" :webhook-gateway="webhookGateway"
        :appearance-gateway="appearanceGateway" :promotion-gateway="promotionGateway" :image-gateway="imageGateway"
        :users-gateway="usersGateway" :downloads-gateway="downloadsGateway" :download-stats-gateway="downloadStatsGateway"
        :operator-name="account.firstName + ' ' + account.lastName"
        :logging-out="busy" @logout="logout"
      />
      <AuthView
        v-else :locale="locale" :busy="busy" :issue="issue" :logout-unconfirmed="logoutUnconfirmed"
        @submit="login" @edit="clearIssue"
      />
    </Transition>
  </SiteFrame>
</template>
