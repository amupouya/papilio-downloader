<script setup lang="ts">
import { computed } from 'vue'
import { PhShieldCheck } from '@phosphor-icons/vue'
import mediaArtwork from '../../../design/papilio-kit/photos/media-still-life.webp'
import type { Locale } from '../../shared/preferences'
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
    <div class="auth-card">
      <section class="auth-panel">
        <SignInForm :copy="copy" :locale="locale" :busy="busy" :notice="notice" @submit="emit('submit', $event)" @edit="emit('edit')" />
        <p class="admin-access"><PhShieldCheck :size="16" aria-hidden="true" />{{ copy.access }}</p>
      </section>
      <figure class="auth-visual" aria-hidden="true">
        <img :src="mediaArtwork" alt="" width="840" height="1050" decoding="async">
      </figure>
    </div>
  </main>
</template>
