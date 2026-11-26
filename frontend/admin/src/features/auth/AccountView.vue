<script setup lang="ts">
import { onMounted, useTemplateRef } from 'vue'
import { PhCheck, PhSignOut, PhUserCircle } from '@phosphor-icons/vue'
import UiButton from '../../shared/ui/UiButton.vue'
import type { Account } from './api'
import type { AuthCopy } from './locales'

defineProps<{ copy: AuthCopy; account: Account; busy: boolean }>()
const emit = defineEmits<{ logout: [] }>()
const heading = useTemplateRef<HTMLHeadingElement>('heading')
onMounted(() => heading.value?.focus())
</script>

<template>
  <div class="auth-content">
    <div class="console-tag"><PhCheck :size="15" weight="bold" aria-hidden="true" />{{ copy.console }}</div>
    <header class="auth-heading">
      <h1 id="auth-title" ref="heading" tabindex="-1">{{ copy.signedIn }}</h1>
      <p>{{ copy.sessionDescription }}</p>
    </header>
    <div class="account-box">
      <PhUserCircle :size="40" weight="duotone" aria-hidden="true" />
      <div>
        <small>{{ copy.name }}</small>
        <strong><bdi>{{ account.firstName }} {{ account.lastName }}</bdi></strong>
        <bdi class="account-mobile" dir="ltr">{{ account.mobile }}</bdi>
      </div>
    </div>
    <UiButton variant="secondary" :busy="busy" @click="emit('logout')">
      <template #icon><PhSignOut class="directional-icon" :size="19" aria-hidden="true" /></template>
      {{ busy ? copy.loggingOut : copy.logout }}
    </UiButton>
  </div>
</template>
