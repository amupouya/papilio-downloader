<script setup lang="ts">
import { computed, defineAsyncComponent, onMounted, reactive, ref, watch } from 'vue'
import { TabsContent, TabsList, TabsRoot, TabsTrigger } from 'reka-ui'
import { PhFloppyDisk } from '@phosphor-icons/vue'
import type { Locale } from '../../shared/preferences'
import UiButton from '../../shared/ui/UiButton.vue'
import BotImageField from '../bot-images/BotImageField.vue'
import type { BotImageGateway } from '../bot-images/api'
import { useBotImage } from '../bot-images/draft'
import { botImageCopy } from '../bot-images/locales'
import type { AppearanceGateway } from './contracts'
import type { AppearanceCopy } from './locales'
import { messageKeys, messageLimits, readMessage, sourceLength, writeMessage } from './message-draft'
import type { MessageDraft, MessageKey } from './message-draft'
import { useAppearanceResource } from './resource'
import './message-editor.css'

const props = defineProps<{
  botId: number; botName: string; gateway: AppearanceGateway; imageGateway: BotImageGateway
  copy: AppearanceCopy; locale: Locale
}>()
const emit = defineEmits<{ busy: [value: boolean]; dirty: [value: boolean] }>()
const MarkdownEditor = defineAsyncComponent(() => import('./MarkdownEditor.vue'))
const MessagePreview = defineAsyncComponent(() => import('./MessagePreview.vue'))
const { record, ready, loading, saving, saved, needsRead, issue, load, save } = useAppearanceResource(
  () => props.gateway.content(props.botId), input => props.gateway.saveContent(props.botId, input),
)
const active = ref<MessageKey>('welcome')
const drafts = reactive<Record<MessageKey, MessageDraft>>({
  welcome: readMessage({}, 'welcome'), help: readMessage({}, 'help'),
})
const submitted = ref(false)
const {
  reference, file, preview, previewFailed, issue: uploadIssue,
  uploading, reset: resetImage, choose: chooseImage, upload,
} = useBotImage(props.botId, props.imageGateway)
const imageCopy = computed(() => botImageCopy[props.locale])
const working = computed(() => uploading.value || saving.value)
const tooLong = (key: MessageKey) => sourceLength(drafts[key].source) > messageLimits[key]
const dirty = computed(() => {
  if (!ready.value) return false
  const texts = record.value?.texts ?? {}
  return Boolean(file.value) || reference.value !== (record.value?.images.welcome ?? '') || messageKeys.some(key => {
    const previous = readMessage(texts, key)
    const next = drafts[key]
    return next.source !== previous.source || Boolean(next.source && next.format !== previous.format)
  })
})
watch(working, value => emit('busy', value))
watch(dirty, value => emit('dirty', value))

function syncDraft() {
  const stored = record.value
  for (const key of messageKeys) drafts[key] = readMessage(stored?.texts ?? {}, key)
  resetImage(stored?.images.welcome)
  submitted.value = false
}

async function refresh() {
  const keepDraft = needsRead.value
  if (await load() && !keepDraft) syncDraft()
}

async function submit() {
  if (working.value || loading.value || needsRead.value) return
  submitted.value = true
  const invalidMessage = messageKeys.find(tooLong)
  if (invalidMessage) active.value = invalidMessage
  else if (await upload()) {
    const texts = { ...record.value?.texts }
    const images = { ...record.value?.images }
    for (const key of messageKeys) writeMessage(texts, key, drafts[key])
    if (reference.value) images.welcome = reference.value
    else delete images.welcome
    if (await save({ texts, images })) syncDraft()
  }
}

onMounted(refresh)
</script>

<template>
  <p v-if="loading" class="appearance-muted" role="status">{{ copy.loading }}</p>
  <p v-if="saved && !dirty" class="appearance-success" role="status">{{ copy.messagesSaved }}</p>
  <p v-if="issue" class="appearance-error" role="alert">{{ copy[issue] }}</p>
  <UiButton v-if="needsRead || (!ready && issue)" variant="secondary" :busy="loading" @click="refresh">
    {{ copy.refresh }}
  </UiButton>

  <form v-if="ready" class="message-workbench motion-enter" novalidate @submit.prevent="submit">
    <TabsRoot :model-value="active" :dir="locale === 'fa' ? 'rtl' : 'ltr'" :unmount-on-hide="false"
      class="message-document" @update:model-value="key => { if (key === 'welcome' || key === 'help') active = key }"
    >
      <TabsList class="message-topics" :aria-label="copy.messages">
        <TabsTrigger v-for="key in messageKeys" :key="key" :value="key" class="message-topic" :disabled="working">
          {{ copy[key] }}
        </TabsTrigger>
      </TabsList>
      <TabsContent v-for="key in messageKeys" :key="key" :value="key" class="message-topic-panel">
        <MarkdownEditor
          :id="'appearance-' + key" v-model="drafts[key].source" v-model:format="drafts[key].format"
          :label="copy[key]" :locale="locale" :copy="copy" :limit="messageLimits[key]" :disabled="working || loading"
          :error="submitted && tooLong(key) ? copy.textTooLong : undefined"
        />
        <BotImageField
          v-if="key === 'welcome'" :locale="locale" :title="copy.welcomeImage" :input-label="copy.imageFile"
          :name="file?.name" :has-image="Boolean(reference)"
          :disabled="working || loading"
          :upload-error="uploadIssue ? imageCopy[uploadIssue] : undefined"
          @choose="chooseImage" @clear="resetImage()"
        />
      </TabsContent>
    </TabsRoot>

    <MessagePreview
      :draft="drafts[active]" :bot-name="botName" :copy="copy" :image-url="active === 'welcome' ? preview : undefined"
      :image-unavailable="active === 'welcome' && previewFailed"
      :fallback="active === 'welcome' ? copy.defaultWelcome : copy.defaultHelp"
    />
    <footer class="message-actions">
      <p class="appearance-muted" aria-live="polite">{{ dirty ? copy.unsaved : copy.defaults }}</p>
      <UiButton type="submit" :busy="working" :disabled="loading || needsRead || !dirty">
        <template #icon><PhFloppyDisk :size="16" aria-hidden="true" /></template>{{ uploading ? imageCopy.uploadingImage : copy.saveMessages }}
      </UiButton>
    </footer>
  </form>
</template>
