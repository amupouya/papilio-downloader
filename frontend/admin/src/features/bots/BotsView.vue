<script setup lang="ts">
import { computed, onMounted, ref, useTemplateRef } from 'vue'
import { PhArrowLeft, PhArrowRight, PhArrowsClockwise, PhCheckCircle, PhPaperPlaneTilt, PhPlus, PhWarningCircle } from '@phosphor-icons/vue'
import type { Locale } from '../../shared/preferences'
import UiButton from '../../shared/ui/UiButton.vue'
import BotAPIDialog from './BotAPIDialog.vue'
import BotTable from './BotTable.vue'
import RegisterBotDialog from './RegisterBotDialog.vue'
import type { Bot, BotGateway } from './contracts'
import { useBotInventory } from './inventory'
import { useBotRegistration } from './registration'
import { botCopy } from './locales'
import './bots.css'

const props = defineProps<{ locale: Locale; gateway: BotGateway }>()
const emit = defineEmits<{
  manageWebhook: [bot: Bot, trigger: HTMLElement]
  manageAppearance: [bot: Bot, trigger: HTMLElement]
  managePromotions: [bot: Bot, trigger: HTMLElement]
}>()
const copy = computed(() => botCopy[props.locale])
const digits = computed(() => new Intl.NumberFormat(props.locale))
const { inventory, listIssue, page, loading, load } = useBotInventory(props.gateway)
const {
  attemptId, issue, confirmed, busy, requiresRefresh, submit, check, clearIssue, reconcileSubmission,
} = useBotRegistration(props.gateway)
const dialogOpen = ref(false)
const heading = useTemplateRef<HTMLHeadingElement>('heading')
let previousFocus: HTMLElement | undefined

onMounted(() => {
  heading.value?.focus()
  void load(1)
})

function openDialog() {
  previousFocus = document.activeElement instanceof HTMLElement ? document.activeElement : undefined
  clearIssue()
  dialogOpen.value = true
}

function closeDialog() {
  dialogOpen.value = false
  clearIssue()
}

function restoreFocus() {
  const target = previousFocus?.isConnected ? previousFocus : heading.value
  target?.focus()
}

async function refreshAfterVerification(operation: Promise<void>) {
  await operation
  if (confirmed.value && attemptId.value === undefined) {
    closeDialog()
    await load(1)
  }
}

async function reconcile() {
  if (await load(1)) {
    reconcileSubmission()
    closeDialog()
  }
}
</script>

<template>
  <main class="bot-workspace" aria-labelledby="bots-title">
    <header class="bots-heading motion-enter">
      <div>
        <h1 id="bots-title" ref="heading" tabindex="-1">{{ copy.title }}</h1>
        <p>{{ copy.subtitle }}</p>
      </div>
      <div class="dialog-actions">
        <BotAPIDialog :copy="copy" :locale="locale" :gateway="gateway" />
        <UiButton v-if="inventory?.total && !listIssue && !requiresRefresh" class="bot-action" :disabled="loading" @click="openDialog">
          <template #icon><PhPlus :size="19" weight="bold" aria-hidden="true" /></template>
          {{ attemptId === undefined ? copy.register : copy.registrationStatus }}
        </UiButton>
      </div>
    </header>

    <Transition name="feedback">
      <p v-if="confirmed" class="bot-confirmation" role="status">
        <PhCheckCircle :size="20" weight="duotone" aria-hidden="true" />
        <bdi>{{ copy.confirmed(confirmed.name) }}</bdi>
      </p>
    </Transition>

    <div v-if="requiresRefresh && !dialogOpen && !listIssue" class="bot-reconcile">
      <p class="bot-alert" role="alert"><PhWarningCircle :size="18" aria-hidden="true" />{{ copy.unconfirmed }}</p>
      <UiButton variant="secondary" class="bot-action" :busy="loading" @click="reconcile">{{ copy.refresh }}</UiButton>
    </div>

    <section class="bot-card motion-enter" aria-labelledby="inventory-title" :aria-busy="loading">
      <header class="bot-card-header">
        <div class="bot-card-title">
          <h2 id="inventory-title">{{ copy.inventory }}</h2>
          <span v-if="inventory && !listIssue" class="bot-count">{{ digits.format(inventory.total) }}</span>
        </div>
        <UiButton v-if="inventory && !listIssue && !requiresRefresh" variant="secondary" :busy="loading" @click="load()">
          <template #icon><PhArrowsClockwise :size="15" aria-hidden="true" /></template>
          {{ copy.refresh }}
        </UiButton>
      </header>

      <div v-if="loading" class="bot-placeholder motion-enter">
        <PhArrowsClockwise class="bot-loading" :size="27" aria-hidden="true" />
        <p role="status">{{ copy.loading }}</p>
      </div>
      <div v-else-if="listIssue" class="bot-placeholder motion-enter">
        <PhWarningCircle :size="32" weight="duotone" aria-hidden="true" />
        <p role="alert">{{ copy[listIssue] }}</p>
        <UiButton v-if="listIssue === 'loadFailed'" variant="secondary" class="bot-action" @click="load()">{{ copy.retry }}</UiButton>
      </div>
      <template v-else-if="inventory?.total">
        <BotTable :bots="inventory.bots" :copy="copy" :locale="locale"
          @manage-webhook="(bot, trigger) => emit('manageWebhook', bot, trigger)"
          @manage-appearance="(bot, trigger) => emit('manageAppearance', bot, trigger)"
          @manage-promotions="(bot, trigger) => emit('managePromotions', bot, trigger)"
        />
        <footer v-if="inventory.pages > 1" class="bot-pagination">
          <span>{{ copy.pageLabel(digits.format(page), digits.format(inventory.pages)) }}</span>
          <div>
            <UiButton variant="secondary" class="bot-action page-button" :disabled="!inventory.hasPrevious" @click="load(page - 1)">
              <template #icon><PhArrowLeft class="directional-icon" :size="15" aria-hidden="true" /></template>
              {{ copy.previous }}
            </UiButton>
            <UiButton variant="secondary" class="bot-action page-button" :disabled="!inventory.hasNext" @click="load(page + 1)">
              <template #icon><PhArrowRight class="directional-icon" :size="15" aria-hidden="true" /></template>
              {{ copy.next }}
            </UiButton>
          </div>
        </footer>
      </template>
      <div v-else-if="inventory" class="bot-empty motion-enter">
        <span class="bot-empty-icon" aria-hidden="true"><PhPaperPlaneTilt :size="26" /></span>
        <h3>{{ copy.emptyTitle }}</h3>
        <p>{{ copy.emptyDescription }}</p>
        <UiButton class="bot-action" :disabled="requiresRefresh" @click="openDialog">
          <template #icon><PhPlus :size="17" weight="bold" aria-hidden="true" /></template>
          {{ attemptId === undefined ? copy.registerFirst : copy.registrationStatus }}
        </UiButton>
      </div>
    </section>

    <RegisterBotDialog
      :open="dialogOpen" :copy="copy" :busy="busy || loading"
      :issue="issue && copy[issue]" :requires-refresh="requiresRefresh"
      :tracking="attemptId !== undefined" :has-bots="Boolean(inventory?.total)"
      @close="closeDialog" @submit="(token, ownerId) => refreshAfterVerification(submit(token, ownerId))" @edit="clearIssue"
      @check="refreshAfterVerification(check())" @refresh="reconcile" @restore-focus="restoreFocus"
    />
  </main>
</template>
