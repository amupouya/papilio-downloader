<script setup lang="ts">
import { computed, nextTick, onMounted, ref, useTemplateRef, watch } from 'vue'
import { DialogContent, DialogDescription, DialogOverlay, DialogPortal, DialogRoot, DialogTitle } from 'reka-ui'
import { PhArrowsClockwise, PhBroadcast, PhImage, PhPause, PhPlay, PhPlus, PhUsers, PhX } from '@phosphor-icons/vue'
import type { Locale } from '../../shared/preferences'
import CopyValue from '../../shared/ui/CopyValue.vue'
import UiButton from '../../shared/ui/UiButton.vue'
import UiTextField from '../../shared/ui/UiTextField.vue'
import BotImageField from '../bot-images/BotImageField.vue'
import type { BotImageGateway } from '../bot-images/api'
import { useBotImage } from '../bot-images/draft'
import { botImageCopy } from '../bot-images/locales'
import { usePromotionChannels } from './channels'
import type { PromotionChannel, PromotionGateway } from './contracts'
import { promotionCopy } from './locales'
import MembershipHistory from './MembershipHistory.vue'
import './promotions.css'

const props = defineProps<{
  botId: number; botName: string; gateway: PromotionGateway; imageGateway: BotImageGateway; locale: Locale; open: boolean
}>()
const emit = defineEmits<{ close: []; restoreFocus: [] }>()
const copy = computed(() => promotionCopy[props.locale])
const imageCopy = computed(() => botImageCopy[props.locale])
const digits = computed(() => new Intl.NumberFormat(props.locale))
const heading = useTemplateRef('heading')
const usernameInput = useTemplateRef('usernameInput')
const bannerHeading = useTemplateRef('bannerHeading')
const { inventory, page, reading, changing, busy: channelBusy, issue, needsRefresh, load, register, change } =
  usePromotionChannels(props.botId, props.gateway)
const { reference, file, preview, previewFailed, issue: uploadIssue, uploading, reset, choose, upload } =
  useBotImage(props.botId, props.imageGateway)
const registering = ref(false)
const username = ref('')
const invalidUsername = ref(false)
const bannerFor = ref<PromotionChannel>()
const historyFor = ref<PromotionChannel>()
const brokenImage = ref(false)
const notice = ref<'registered' | 'bannerSaved'>()
const busy = computed(() => channelBusy.value || uploading.value)
const editing = computed(() => registering.value || bannerFor.value !== undefined)
const bannerDirty = computed(() => {
  const channel = bannerFor.value
  const saved = inventory.value?.channels.find(item => item.id === channel?.id) ?? channel
  return !!file.value || (reference.value || null) !== saved?.banner
})
watch(preview, () => { brokenImage.value = false })
onMounted(() => { void load() })

function requestClose(open: boolean) {
  if (!open && changing.value === undefined && !uploading.value) emit('close')
}

async function openRegistration() {
  username.value = ''
  invalidUsername.value = false
  notice.value = undefined
  registering.value = true
  await nextTick()
  usernameInput.value?.focus()
}

async function submitRegistration() {
  const value = username.value.trim()
  invalidUsername.value = !/^@?[a-z][a-z0-9_]{0,31}$/i.test(value)
  if (invalidUsername.value) usernameInput.value?.focus()
  else if (await register(value)) {
    notice.value = 'registered'
    registering.value = false
  }
}

async function editBanner(channel: PromotionChannel) {
  notice.value = undefined
  bannerFor.value = channel
  reset(channel.banner ?? '')
  await nextTick()
  bannerHeading.value?.focus()
}

async function submitBanner() {
  const channel = bannerFor.value
  if (channel && bannerDirty.value && !busy.value && !needsRefresh.value && await upload()) {
    if (await change(channel.id, { banner_url: reference.value || null })) {
      notice.value = 'bannerSaved'
      bannerFor.value = undefined
      reset()
    }
  }
}
</script>

<template>
  <DialogRoot :open="open" @update:open="requestClose">
    <DialogPortal>
      <DialogOverlay class="dialog-overlay" />
      <DialogContent class="dialog-sheet promotions-dialog"
        @open-auto-focus.prevent="heading?.focus()" @close-auto-focus.prevent="emit('restoreFocus')"
      >
        <header class="dialog-header">
          <div ref="heading" class="promotion-heading" tabindex="-1">
            <DialogTitle class="dialog-title">{{ copy.title }}</DialogTitle>
            <p class="promotion-bot"><bdi>{{ botName }}</bdi></p>
            <DialogDescription class="dialog-description">{{ copy.description }}</DialogDescription>
          </div>
          <button type="button" class="control icon-control dialog-close" :aria-label="copy.close"
            :disabled="changing !== undefined || uploading" @click="requestClose(false)"
          ><PhX :size="18" aria-hidden="true" /></button>
        </header>

        <p v-if="issue" class="promotion-alert" role="alert">{{ copy[issue] }}</p>
        <p v-if="notice" class="promotion-notice" role="status">{{ copy[notice] }}</p>
        <div v-if="issue !== 'forbidden'" class="promotion-tools">
          <p v-if="reading" class="promotion-muted" role="status">{{ copy.loading }}</p>
          <UiButton v-if="inventory" :disabled="busy || editing || needsRefresh" @click="openRegistration">
            <template #icon><PhPlus :size="15" aria-hidden="true" /></template>{{ copy.add }}
          </UiButton>
          <UiButton variant="secondary" :disabled="busy" @click="load()">
            <template #icon><PhArrowsClockwise :size="15" aria-hidden="true" /></template>{{ copy.refresh }}
          </UiButton>
        </div>

        <form v-if="registering && inventory" class="promotion-editor motion-enter" novalidate @submit.prevent="submitRegistration">
          <UiTextField
            id="promotion-username" ref="usernameInput" v-model="username" type="text" autocomplete="off" direction="ltr"
            :label="copy.username" :hint="copy.usernameHint" :disabled="busy"
            :error="invalidUsername ? copy.usernameError : undefined" @update:model-value="invalidUsername = false"
          />
          <div class="promotion-actions">
            <UiButton variant="secondary" :disabled="busy" @click="registering = false">{{ copy.cancel }}</UiButton>
            <UiButton type="submit" :busy="changing === 'register'" :disabled="busy || needsRefresh">{{ copy.register }}</UiButton>
          </div>
        </form>
        <form v-if="bannerFor && inventory" class="promotion-editor motion-enter" @submit.prevent="submitBanner">
          <h3 ref="bannerHeading" class="promotion-heading" tabindex="-1"><bdi>{{ bannerFor.title }}</bdi></h3>
          <BotImageField
            :locale="locale" :title="copy.banner" :input-label="copy.bannerFile" :name="file?.name"
            :has-image="Boolean(reference)" :disabled="busy" :upload-error="uploadIssue && imageCopy[uploadIssue]"
            @choose="choose" @clear="reset()"
          />
          <p v-if="previewFailed || brokenImage" class="promotion-muted">{{ imageCopy.imageUnavailable }}</p>
          <img v-else-if="preview" :key="preview" class="promotion-banner" :src="preview"
            :alt="copy.bannerPreview" referrerpolicy="no-referrer" @error="brokenImage = true"
          >
          <div class="promotion-actions">
            <UiButton variant="secondary" :disabled="busy" @click="bannerFor = undefined; reset()">{{ copy.cancel }}</UiButton>
            <UiButton type="submit" :busy="uploading || changing === bannerFor.id" :disabled="busy || needsRefresh || !bannerDirty">
              {{ uploading ? imageCopy.uploadingImage : copy.saveBanner }}
            </UiButton>
          </div>
        </form>

        <div v-if="inventory" :aria-busy="busy">
          <ul v-if="inventory.channels.length" class="promotion-list motion-enter" role="list">
            <li v-for="channel in inventory.channels" :key="channel.id" class="promotion-row">
              <span class="promotion-icon" aria-hidden="true"><PhBroadcast :size="18" /></span>
              <div class="promotion-identity">
                <strong><bdi>{{ channel.title }}</bdi></strong>
                <bdi class="promotion-muted" dir="ltr">@{{ channel.username }}</bdi>
                <CopyValue :value="channel.id" :locale="locale" :label="locale === 'fa' ? 'کپی شناسهٔ چنل' : 'Copy promotion ID'" />
              </div>
              <span class="promotion-status" :data-active="channel.active" aria-live="polite">
                {{ channel.active ? copy.required : copy.paused }}
              </span>
              <div class="promotion-actions promotion-row-actions">
                <UiButton variant="secondary" :disabled="busy || editing" :aria-expanded="historyFor?.id === channel.id" @click="historyFor = historyFor?.id === channel.id ? undefined : channel">
                  <template #icon><PhUsers :size="15" aria-hidden="true" /></template>{{ locale === 'fa' ? 'عضویت‌ها' : 'Memberships' }}
                </UiButton>
                <UiButton variant="secondary" :disabled="busy || editing || needsRefresh" @click="editBanner(channel)">
                  <template #icon><PhImage :size="15" aria-hidden="true" /></template>{{ copy.editBanner }}
                </UiButton>
                <UiButton variant="secondary" :busy="!bannerFor && changing === channel.id"
                  :disabled="busy || editing || needsRefresh" @click="change(channel.id, { active: !channel.active })"
                >
                  <template #icon><component :is="channel.active ? PhPause : PhPlay" :size="15" aria-hidden="true" /></template>
                  {{ channel.active ? copy.pause : copy.activate }}
                </UiButton>
              </div>
            </li>
          </ul>
          <p v-else-if="!reading && !issue" class="promotion-empty">{{ copy.empty }}</p>
          <footer v-if="inventory.pages > 1" class="promotion-pagination">
            <span class="promotion-muted">{{ copy.page(digits.format(page), digits.format(inventory.pages)) }}</span>
            <div>
              <UiButton variant="secondary" :disabled="busy || editing || needsRefresh || !inventory.hasPrevious" @click="load(page - 1)">{{ copy.previous }}</UiButton>
              <UiButton variant="secondary" :disabled="busy || editing || needsRefresh || !inventory.hasNext" @click="load(page + 1)">{{ copy.next }}</UiButton>
            </div>
          </footer>
        </div>
        <MembershipHistory v-if="historyFor" :key="historyFor.id" :bot-id="botId" :channel="historyFor" :locale="locale" :gateway="gateway" @close="historyFor = undefined" />
      </DialogContent>
    </DialogPortal>
  </DialogRoot>
</template>
