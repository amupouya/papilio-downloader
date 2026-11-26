<script setup lang="ts">
import { computed } from 'vue'
import { PhShieldCheck } from '@phosphor-icons/vue'
import type { Locale } from '../../shared/preferences'
import DownloadArtwork from './DownloadArtwork.vue'
import SignInForm from './SignInForm.vue'
import { authCopy } from './locales'
import type { AuthIssue, SignInInput } from './api'
import './auth.css'

const props = defineProps<{ locale: Locale; busy: boolean; issue?: AuthIssue; logoutUnconfirmed: boolean }>()
const emit = defineEmits<{ submit: [input: SignInInput]; edit: [] }>()
const copy = computed(() => authCopy[props.locale])
const notice = computed(() => {
  if (props.issue) return copy.value[props.issue]
  return props.logoutUnconfirmed ? copy.value.logoutUnconfirmed : undefined
})
</script>

<template>
  <main class="auth-layout" aria-labelledby="auth-title">
    <section class="auth-panel">
      <SignInForm :copy="copy" :locale="locale" :busy="busy" :notice="notice" @submit="emit('submit', $event)" @edit="emit('edit')" />
      <p class="admin-access"><PhShieldCheck :size="17" weight="duotone" aria-hidden="true" />{{ copy.access }}</p>
    </section>
    <DownloadArtwork :copy="copy" />
  </main>
</template>
