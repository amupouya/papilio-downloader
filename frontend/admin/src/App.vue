<script setup lang="ts">
import SiteFrame from './app/SiteFrame.vue'
import WorkspaceView from './app/WorkspaceView.vue'
import AuthView from './features/auth/AuthView.vue'
import { useAdminSession } from './features/auth/session'
import { createBotGateway } from './features/bots/api'
import { createWebhookGateway } from './features/webhooks/api'

const { account, authorizedRequest, busy, clearIssue, issue, login, logout, logoutUnconfirmed } = useAdminSession()
const botGateway = createBotGateway(authorizedRequest)
const webhookGateway = createWebhookGateway(authorizedRequest)
</script>

<template>
  <SiteFrame v-slot="{ locale }">
    <Transition name="feedback" mode="out-in">
      <WorkspaceView
        v-if="account" :locale="locale" :gateway="botGateway" :webhook-gateway="webhookGateway"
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
