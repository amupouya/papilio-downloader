<script setup lang="ts">
import { computed, defineAsyncComponent, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { TabsContent, TabsList, TabsRoot, TabsTrigger } from 'reka-ui'
import { PhFloppyDisk } from '@phosphor-icons/vue'
import type { Locale } from '../../shared/preferences'
import UiButton from '../../shared/ui/UiButton.vue'
import UiSelect from '../../shared/ui/UiSelect.vue'
import BotImageField from '../bot-images/BotImageField.vue'
import type { BotImageGateway } from '../bot-images/api'
import { useBotImage } from '../bot-images/draft'
import { botImageCopy } from '../bot-images/locales'
import type { AppearanceGateway } from './contracts'
import type { AppearanceCopy } from './locales'
import { messageKeys, messageLimits, readMessage, sourceLength, writeMessage } from './message-draft'
import type { MessageDraft, MessageKey } from './message-draft'
import { useAppearanceResource } from './resource'
import { imageOptions, textOptions, variableNames } from './appearance-slots'
import './message-editor.css'

const props = defineProps<{
  botId: number; botName: string; gateway: AppearanceGateway; imageGateway: BotImageGateway
  copy: AppearanceCopy; locale: Locale
}>()
const emit = defineEmits<{ busy: [value: boolean]; dirty: [value: boolean]; savedText: [texts: Readonly<Record<string, string>>] }>()
const MarkdownEditor = defineAsyncComponent(() => import('./MarkdownEditor.vue'))
const MessagePreview = defineAsyncComponent(() => import('./MessagePreview.vue'))
const { record, ready, loading, saving, saved, needsRead, issue, load, save } = useAppearanceResource(
  () => props.gateway.content(props.botId), input => props.gateway.saveContent(props.botId, input),
)
const active = ref<MessageKey | 'extra'>('welcome')
const imageKey = ref('welcome')
const textKey = ref('search_menu')
const imagePicker = ref('search')
const buttonKeys = ref<readonly string[]>([])
const textEdits = ref<Record<string, string>>({})
const imageEdits = ref<Record<string, string>>({})
const extras = computed(() => props.locale === 'fa' ? { title: 'متن‌ها و تصویرهای دیگر', text: 'متن قابل ویرایش', value: 'متن سفارشی', image: 'تصویر بخش', fallback: 'در صورت خالی بودن، متن پیش‌فرض بات نمایش داده می‌شود.', variable: 'متغیرهای قابل استفاده' } : { title: 'Other text and images', text: 'Text to edit', value: 'Custom text', image: 'Screen image', fallback: 'Leave empty to use the bot default.', variable: 'Available variables' })
const textsForEditor = computed(() => textOptions(props.locale, buttonKeys.value))
const imagesForEditor = computed(() => imageOptions(props.locale))
const variables = computed(() => variableNames(textKey.value))
const extraSource = computed({
  get: () => textEdits.value[textKey.value] ?? record.value?.texts[textKey.value] ?? '',
  set: (value: string) => { textEdits.value[textKey.value] = value.trim() ? value : '' },
})
const selectedDraft = computed<MessageDraft>(() => active.value === 'extra' ? { source: extraSource.value, format: 'plain' } : drafts[active.value])
const direction = computed(() => props.locale === 'fa' ? 'rtl' : 'ltr')
const catalogue = new AbortController()
onBeforeUnmount(() => catalogue.abort())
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
  const images = { ...imageEdits.value, [imageKey.value]: reference.value }
  const savedImages = record.value?.images ?? {}
  return Boolean(file.value)
    || Object.entries(textEdits.value).some(([key, value]) => value !== (texts[key] ?? ''))
    || Object.entries(images).some(([key, value]) => value !== (savedImages[key] ?? ''))
    || messageKeys.some(key => {
      const previous = readMessage(texts, key)
      const next = drafts[key]
      return next.source !== previous.source || Boolean(next.source && next.format !== previous.format)
    })
})
watch(working, value => emit('busy', value))
watch(dirty, value => emit('dirty', value))

function syncDraft() {
  const stored = record.value
  emit('savedText', stored?.texts ?? {})
  for (const key of messageKeys) drafts[key] = readMessage(stored?.texts ?? {}, key)
  textEdits.value = {}
  imageEdits.value = {}
  resetImage(stored?.images[imageKey.value])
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
    const images = { ...record.value?.images, ...imageEdits.value }
    for (const [key, value] of Object.entries(textEdits.value)) {
      if (value) texts[key] = value
      else delete texts[key]
    }
    for (const key of messageKeys) writeMessage(texts, key, drafts[key])
    if (reference.value) images[imageKey.value] = reference.value
    else delete images[imageKey.value]
    for (const key of Object.keys(images)) if (!images[key]) delete images[key]
    if (await save({ texts, images })) syncDraft()
  }
}

function changeImage(next: string) {
  if (file.value || working.value || next === imageKey.value) return
  if (reference.value !== (record.value?.images[imageKey.value] ?? '')) imageEdits.value[imageKey.value] = reference.value
  else delete imageEdits.value[imageKey.value]
  imageKey.value = next
  resetImage(imageEdits.value[next] ?? record.value?.images[next])
}

function changeTopic(next: string) {
  if (file.value || working.value) return
  if (next === 'welcome' || next === 'help' || next === 'extra') {
    active.value = next
    changeImage(next === 'extra' ? imagePicker.value : next)
  }
}

function pickImage(next: string) {
  imagePicker.value = next
  changeImage(next)
}

onMounted(() => {
  void refresh()
  void props.gateway.buttons(props.botId, catalogue.signal).then(items => {
    if (!catalogue.signal.aborted) buttonKeys.value = items.map(item => item.key)
  }).catch(() => undefined)
})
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
      class="message-document" @update:model-value="changeTopic"
    >
      <TabsList class="message-topics" :aria-label="copy.messages">
        <TabsTrigger v-for="key in messageKeys" :key="key" :value="key" class="message-topic" :disabled="working || (!!file && active !== key)">
          {{ copy[key] }}
        </TabsTrigger>
        <TabsTrigger value="extra" class="message-topic" :disabled="working || (!!file && active !== 'extra')">{{ extras.title }}</TabsTrigger>
      </TabsList>
      <TabsContent v-for="key in messageKeys" :key="key" :value="key" class="message-topic-panel">
        <MarkdownEditor
          :id="'appearance-' + key" v-model="drafts[key].source" v-model:format="drafts[key].format"
          :label="copy[key]" :locale="locale" :copy="copy" :limit="messageLimits[key]" :disabled="working || loading"
          :error="submitted && tooLong(key) ? copy.textTooLong : undefined"
        />
        <BotImageField
          v-if="active === key" :locale="locale" :title="key === 'welcome' ? copy.welcomeImage : extras.image" :input-label="copy.imageFile"
          :name="file?.name" :has-image="Boolean(reference)"
          :disabled="working || loading"
          :upload-error="uploadIssue ? imageCopy[uploadIssue] : undefined"
          @choose="chooseImage" @clear="resetImage()"
        />
      </TabsContent>
      <TabsContent value="extra" class="message-topic-panel">
        <div class="extra-surface-selects">
          <UiSelect v-model="textKey" :label="extras.text" :options="textsForEditor" :dir="direction" :disabled="working" />
          <UiSelect :model-value="imagePicker" :label="extras.image" :options="imagesForEditor" :dir="direction"
            :disabled="working || !!file" @update:model-value="pickImage" />
        </div>
        <div class="field">
          <label for="appearance-extra-text">{{ extras.value }}</label>
          <textarea id="appearance-extra-text" v-model="extraSource" class="control extra-copy" dir="auto"
            :maxlength="textKey.startsWith('button_') ? 128 : 4096" :disabled="working" rows="3" />
          <p v-if="variables.length" class="appearance-muted">{{ extras.variable }} · <bdi>{{ variables.join(' · ') }}</bdi></p>
        </div>
        <BotImageField v-if="active === 'extra'" :locale="locale" :title="extras.image" :input-label="copy.imageFile"
          :name="file?.name" :has-image="Boolean(reference)" :disabled="working || loading"
          :upload-error="uploadIssue ? imageCopy[uploadIssue] : undefined" @choose="chooseImage" @clear="resetImage()" />
      </TabsContent>
    </TabsRoot>

    <MessagePreview
      :draft="selectedDraft" :bot-name="botName" :copy="copy" :image-url="preview"
      :image-unavailable="previewFailed"
      :fallback="active === 'welcome' ? copy.defaultWelcome : active === 'help' ? copy.defaultHelp : extras.fallback"
    />
    <footer class="message-actions">
      <p class="appearance-muted" aria-live="polite">{{ dirty ? copy.unsaved : copy.defaults }}</p>
      <UiButton type="submit" :busy="working" :disabled="loading || needsRead || !dirty">
        <template #icon><PhFloppyDisk :size="16" aria-hidden="true" /></template>{{ uploading ? imageCopy.uploadingImage : copy.saveMessages }}
      </UiButton>
    </footer>
  </form>
</template>

<style scoped>
.extra-surface-selects { display: flex; flex-wrap: wrap; gap: .4rem; margin-block-end: .6rem; }
.extra-copy { inline-size: 100%; min-block-size: 4rem; padding: .5rem; resize: vertical; font: inherit; }
</style>
