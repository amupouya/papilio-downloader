<script setup lang="ts">
import { computed } from 'vue'
import { PhShieldCheck } from '@phosphor-icons/vue'
import type { Locale } from '../../shared/preferences'
import AccountView from './AccountView.vue'
import DownloadArtwork from './DownloadArtwork.vue'
import SignInForm from './SignInForm.vue'
import { authCopy } from './locales'
import { useAdminSession } from './session'
import './auth.css'

const props = defineProps<{ locale: Locale }>()
const copy = computed(() => authCopy[props.locale])
const { account, busy, clearIssue, issue, login, logout, logoutUnconfirmed } = useAdminSession()
const notice = computed(() => {
  if (issue.value) return copy.value[issue.value]
  return logoutUnconfirmed.value ? copy.value.logoutUnconfirmed : undefined
})
</script>

<template>
  <main class="auth-layout" aria-labelledby="auth-title">
    <section class="auth-panel">
      <Transition name="scene" mode="out-in">
        <AccountView v-if="account" :account="account" :copy="copy" :busy="busy" @logout="logout" />
        <SignInForm v-else :copy="copy" :busy="busy" :notice="notice" @submit="login" @edit="clearIssue" />
      </Transition>
      <p class="admin-access"><PhShieldCheck :size="17" weight="duotone" aria-hidden="true" />{{ copy.access }}</p>
    </section>
    <DownloadArtwork :copy="copy" />
  </main>
</template>
