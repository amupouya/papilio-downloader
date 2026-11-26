<script setup lang="ts">
import { computed, ref, shallowRef } from 'vue'
import { PhPaperPlaneTilt, PhSignOut, PhUserCircle } from '@phosphor-icons/vue'
import BotsView from '../features/bots/BotsView.vue'
import type { Bot, BotGateway } from '../features/bots/contracts'
import WebhookDialog from '../features/webhooks/WebhookDialog.vue'
import type { WebhookGateway } from '../features/webhooks/contracts'
import type { Locale } from '../shared/preferences'
import UiButton from '../shared/ui/UiButton.vue'

const props = defineProps<{
  locale: Locale
  gateway: BotGateway
  webhookGateway: WebhookGateway
  operatorName: string
  loggingOut?: boolean
}>()
const emit = defineEmits<{ logout: [] }>()
const copy = computed(() => props.locale === 'fa'
  ? { workspace: 'محیط مدیریت', nav: 'بات‌های تلگرام', operator: 'مدیر', logout: 'خروج از حساب', loggingOut: 'در حال خروج…' }
  : { workspace: 'Workspace', nav: 'Telegram bots', operator: 'Administrator', logout: 'Sign out', loggingOut: 'Signing out…' })

const webhookBot = shallowRef<Bot>()
const webhookOpen = ref(false)
let webhookTrigger: HTMLElement | undefined

function manageWebhook(bot: Bot, trigger: HTMLElement) {
  webhookTrigger = trigger
  webhookBot.value = bot
  webhookOpen.value = true
}

function restoreWebhookFocus() {
  webhookBot.value = undefined
  webhookTrigger?.focus()
  webhookTrigger = undefined
}
</script>

<template>
  <div class="admin-workspace">
    <aside class="workspace-sidebar motion-enter">
      <div>
        <p class="workspace-label">{{ copy.workspace }}</p>
        <nav :aria-label="copy.workspace">
          <a class="workspace-current" href="#bots-title" aria-current="page">
            <PhPaperPlaneTilt :size="18" weight="duotone" aria-hidden="true" />{{ copy.nav }}
          </a>
        </nav>
      </div>
      <div class="workspace-operator">
        <div class="operator-profile">
          <span class="operator-icon" aria-hidden="true"><PhUserCircle :size="23" weight="duotone" /></span>
          <div>
            <small>{{ copy.operator }}</small>
            <strong><bdi>{{ operatorName }}</bdi></strong>
          </div>
        </div>
        <UiButton variant="secondary" class="workspace-logout" :busy="loggingOut" @click="emit('logout')">
          <template #icon><PhSignOut :size="16" class="directional-icon" aria-hidden="true" /></template>
          {{ loggingOut ? copy.loggingOut : copy.logout }}
        </UiButton>
      </div>
    </aside>
    <BotsView :locale="locale" :gateway="gateway" @manage-webhook="manageWebhook" />
    <WebhookDialog
      v-if="webhookBot" :key="webhookBot.id" :bot-id="webhookBot.id" :bot-name="webhookBot.name"
      :open="webhookOpen" :locale="locale" :gateway="webhookGateway"
      @close="webhookOpen = false" @restore-focus="restoreWebhookFocus"
    />
  </div>
</template>

<style scoped>
.admin-workspace {
  display: grid;
  grid-template-columns: 13.6rem minmax(0, 1fr);
  gap: clamp(1rem, 2.4vw, 2rem);
  max-inline-size: 76rem;
  min-block-size: 36rem;
  margin-inline: auto;
}
.workspace-sidebar {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 1.75rem;
  padding: 1rem;
  border: 1px solid var(--line);
  border-radius: 19px;
  background: var(--surface);
}
.workspace-label {
  padding: .45rem .5rem .9rem;
  color: var(--muted);
  font-size: .82rem;
  font-weight: 680;
}
.workspace-current {
  display: flex;
  align-items: center;
  gap: .6rem;
  padding: .75rem;
  border-radius: 10px;
  background: var(--accent-soft);
  color: var(--accent);
  font-size: .87rem;
  font-weight: 680;
  text-decoration: none;
  transition: background var(--motion-fast), color var(--motion-fast);
}
.workspace-current:hover { background: var(--hover); }
.workspace-current:focus-visible { outline: 2px solid var(--focus); outline-offset: 3px; }
.workspace-operator { display: grid; gap: .7rem; }
.operator-profile {
  display: flex;
  align-items: center;
  gap: .6rem;
  padding: .75rem .3rem;
  border-block-start: 1px solid var(--line);
}
.operator-icon {
  display: grid;
  place-items: center;
  flex: none;
  inline-size: 2.25rem;
  block-size: 2.25rem;
  border-radius: 10px;
  color: var(--accent);
  background: var(--accent-soft);
}
.operator-profile div { min-inline-size: 0; overflow-wrap: anywhere; }
.operator-profile small { display: block; color: var(--muted); font-size: .71rem; }
.operator-profile strong { display: block; font-size: .82rem; }
.workspace-logout { min-block-size: 2.3rem; font-size: .78rem; }
@media (max-width: 820px) {
  .admin-workspace { grid-template-columns: minmax(0, 1fr); }
  .workspace-sidebar { flex-direction: row; align-items: flex-start; flex-wrap: wrap; gap: .6rem 1rem; padding: .65rem; }
  .workspace-label { padding: .2rem .4rem .4rem; font-size: .74rem; }
  .workspace-current { padding: .5rem; font-size: .79rem; }
  .operator-profile { border: 0; padding: .1rem 0; }
  .workspace-operator { gap: .3rem; }
  .workspace-logout { padding-inline: .5rem; min-block-size: 2rem; }
}
</style>
