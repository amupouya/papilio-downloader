<script setup lang="ts">
import { computed, onMounted, useTemplateRef } from 'vue'
import type { Locale } from '../../shared/preferences'
import type { Account } from '../auth/api'
import type { AccountGateway } from './api'
import AccountProfile from './AccountProfile.vue'
import AccountSessions from './AccountSessions.vue'

const props = defineProps<{ locale: Locale; gateway: AccountGateway }>()
const emit = defineEmits<{ profile: [account: Account]; revoked: [] }>()
const copy = computed(() => props.locale === 'fa'
  ? { title: 'حساب من', intro: 'نام، رمز عبور و نشست‌های فعال حساب مدیریت.' }
  : { title: 'My account', intro: 'Manage your name, password and active administrator sessions.' })
const heading = useTemplateRef('heading')
onMounted(() => heading.value?.focus())
</script>
<template>
  <main class="panel-page motion-enter" aria-labelledby="account-title">
    <header class="panel-heading"><div><h1 id="account-title" ref="heading" tabindex="-1">{{ copy.title }}</h1><p>{{ copy.intro }}</p></div></header>
    <div class="account-layout">
      <AccountProfile :gateway="gateway" :locale="locale" @profile="emit('profile', $event)" />
      <AccountSessions :gateway="gateway" :locale="locale" @revoked="emit('revoked')" />
    </div>
  </main>
</template>
<style scoped>
.account-layout { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.4fr); gap: .65rem; align-items: start; }
@media (max-width: 850px) { .account-layout { grid-template-columns: 1fr; } }
</style>
