<script setup lang="ts">
import { computed, nextTick, ref, shallowRef, useTemplateRef, watch } from 'vue'
import {
  DialogContent, DialogDescription, DialogOverlay, DialogPortal, DialogRoot, DialogTitle,
  TabsContent, TabsList, TabsRoot, TabsTrigger,
} from 'reka-ui'
import { PhDeviceMobile, PhSlidersHorizontal, PhSmiley, PhTextAa, PhUserCircle, PhX } from '@phosphor-icons/vue'
import type { Locale } from '../../shared/preferences'
import UiButton from '../../shared/ui/UiButton.vue'
import type { BotImageGateway } from '../bot-images/api'
import { miniAppCopy } from '../miniapp-appearance/locales'
import MiniAppAppearanceForm from '../miniapp-appearance/MiniAppAppearanceForm.vue'
import ButtonEditor from './ButtonEditor.vue'
import { buttonCatalogCopy } from './button-catalog'
import BotSettingsForm from './BotSettingsForm.vue'
import ContentForm from './ContentForm.vue'
import EmojiPackManager from './EmojiPackManager.vue'
import type { AppearanceGateway } from './contracts'
import { appearanceCopy } from './locales'
import './appearance.css'

const props = defineProps<{
  open: boolean; botId: number; botName: string; botUsername: string | null; locale: Locale; gateway: AppearanceGateway; imageGateway: BotImageGateway
}>()
const emit = defineEmits<{ close: []; restoreFocus: [] }>()
const copy = computed(() => appearanceCopy[props.locale])
const heading = useTemplateRef('heading')
const busy = ref(false)
const messagesDirty = ref(false)
const buttonDirty = ref(false)
const settingsDirty = ref(false)
const packsDirty = ref(false)
const miniAppDirty = ref(false)
const savedTexts = shallowRef<Readonly<Record<string, string>>>({})
const confirmDiscard = ref(false)
const keepEditing = useTemplateRef('keepEditing')
let previousFocus: HTMLElement | undefined
const panel = ref<'messages' | 'button' | 'settings' | 'packs' | 'miniapp'>('messages')
const openedButtons = ref(false)
const openedSettings = ref(false)
const openedPacks = ref(false)
const openedMiniApp = ref(false)
const dirty = computed(() => messagesDirty.value || buttonDirty.value || settingsDirty.value || packsDirty.value || miniAppDirty.value)
watch(panel, value => {
  if (value === 'button') openedButtons.value = true
  if (value === 'settings') openedSettings.value = true
  if (value === 'packs') openedPacks.value = true
  if (value === 'miniapp') openedMiniApp.value = true
})
watch(dirty, value => {
  if (!value) confirmDiscard.value = false
})

async function requestClose(open: boolean) {
  if (open || busy.value) return
  if (confirmDiscard.value) return resumeEditing()
  if (!dirty.value) {
    emit('close')
    return
  }
  previousFocus = document.activeElement instanceof HTMLElement ? document.activeElement : undefined
  confirmDiscard.value = true
  await nextTick()
  keepEditing.value?.focus()
}

async function resumeEditing() {
  confirmDiscard.value = false
  await nextTick()
  previousFocus?.focus()
}

function focusHeading(event: Event) {
  event.preventDefault()
  heading.value?.focus()
}

function restoreFocus(event: Event) {
  event.preventDefault()
  emit('restoreFocus')
}
</script>

<template>
  <DialogRoot :open="open" @update:open="requestClose">
    <DialogPortal>
      <DialogOverlay class="dialog-overlay" />
      <DialogContent class="dialog-sheet appearance-dialog" @open-auto-focus="focusHeading" @close-auto-focus="restoreFocus">
        <header class="dialog-header">
          <div ref="heading" tabindex="-1" class="appearance-heading">
            <DialogTitle class="dialog-title">{{ copy.title }}</DialogTitle>
            <div class="appearance-bot"><bdi>{{ botName }}</bdi></div>
            <DialogDescription class="dialog-description">{{ copy.description }}</DialogDescription>
          </div>
          <button type="button" class="control icon-control dialog-close" :aria-label="copy.close" :disabled="busy" @click="requestClose(false)">
            <PhX :size="18" aria-hidden="true" />
          </button>
        </header>
        <section v-if="confirmDiscard" class="appearance-discard motion-enter" :aria-label="copy.unsaved">
          <p role="status">{{ copy.discardQuestion }}</p>
          <div class="appearance-actions">
            <UiButton ref="keepEditing" variant="secondary" :disabled="busy" @click="resumeEditing">{{ copy.keepEditing }}</UiButton>
            <UiButton class="discard-button" variant="secondary" :disabled="busy" @click="emit('close')">{{ copy.discard }}</UiButton>
          </div>
        </section>
        <TabsRoot v-model="panel" :dir="locale === 'fa' ? 'rtl' : 'ltr'" :unmount-on-hide="false">
          <TabsList class="appearance-tabs" :aria-label="copy.title">
            <TabsTrigger class="appearance-tab" value="messages" :disabled="busy">
              <PhTextAa :size="18" aria-hidden="true" />{{ copy.messages }}
            </TabsTrigger>
            <TabsTrigger class="appearance-tab" value="button" :disabled="busy">
              <PhSlidersHorizontal :size="18" aria-hidden="true" />{{ buttonCatalogCopy[locale].title }}
            </TabsTrigger>
            <TabsTrigger class="appearance-tab" value="settings" :disabled="busy">
              <PhUserCircle :size="17" aria-hidden="true" />{{ locale === 'fa' ? 'پروفایل و مینی‌اپ' : 'Profile and mini app' }}
            </TabsTrigger>
            <TabsTrigger class="appearance-tab" value="packs" :disabled="busy">
              <PhSmiley :size="17" aria-hidden="true" />{{ locale === 'fa' ? 'بسته‌های ایموجی' : 'Emoji packs' }}
            </TabsTrigger>
            <TabsTrigger class="appearance-tab" value="miniapp" :disabled="busy">
              <PhDeviceMobile :size="17" aria-hidden="true" />{{ miniAppCopy[locale].tab }}
            </TabsTrigger>
          </TabsList>
          <TabsContent value="messages" class="appearance-panel">
            <ContentForm :bot-id="botId" :bot-name="botName" :gateway="gateway" :image-gateway="imageGateway" :copy="copy" :locale="locale"
              @busy="busy = $event" @dirty="messagesDirty = $event" @saved-text="savedTexts = $event"
            />
          </TabsContent>
          <TabsContent value="button" class="appearance-panel">
            <ButtonEditor v-if="openedButtons" :bot-id="botId" :gateway="gateway" :copy="copy" :locale="locale" :texts="savedTexts"
              @busy="busy = $event" @dirty="buttonDirty = $event"
            />
          </TabsContent>
          <TabsContent value="settings" class="appearance-panel">
            <BotSettingsForm v-if="openedSettings" :bot-id="botId" :bot-name="botName" :gateway="gateway" :locale="locale"
              @busy="busy = $event" @dirty="settingsDirty = $event" />
          </TabsContent>
          <TabsContent value="packs" class="appearance-panel">
            <EmojiPackManager v-if="openedPacks" :bot-id="botId" :gateway="gateway" :locale="locale"
              @busy="busy = $event" @dirty="packsDirty = $event" />
          </TabsContent>
          <TabsContent value="miniapp" class="appearance-panel">
            <MiniAppAppearanceForm v-if="openedMiniApp" :bot-id="botId" :bot-username="botUsername" :gateway="gateway" :locale="locale" :image-gateway="imageGateway"
              @busy="busy = $event" @dirty="miniAppDirty = $event" />
          </TabsContent>
        </TabsRoot>
      </DialogContent>
    </DialogPortal>
  </DialogRoot>
</template>
