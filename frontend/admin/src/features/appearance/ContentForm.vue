<script setup lang="ts">
import { computed, defineAsyncComponent, onMounted, reactive, ref, watch } from 'vue'
import { TabsContent, TabsList, TabsRoot, TabsTrigger } from 'reka-ui'
import { PhImage, PhFloppyDisk } from '@phosphor-icons/vue'
import type { Locale } from '../../shared/preferences'
import UiButton from '../../shared/ui/UiButton.vue'
import UiTextField from '../../shared/ui/UiTextField.vue'
import type { AppearanceGateway } from './contracts'
import type { AppearanceCopy } from './locales'
import { messageKeys, messageLimits, readMessage, sourceLength, writeMessage } from './message-draft'
import type { MessageDraft, MessageKey } from './message-draft'
import { useAppearanceResource } from './resource'
import './message-editor.css'

const props = defineProps<{ botId: number; botName: string; gateway: AppearanceGateway; copy: AppearanceCopy; locale: Locale }>()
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
const image = ref('')
const submitted = ref(false)
const imageURL = computed(() => {
  try {
    const address = new URL(image.value.trim())
    if (address.protocol === 'https:' && !address.username && !address.password) return address.href
  } catch {
    return undefined
  }
  return undefined
})
const invalidImage = computed(() => Boolean(image.value.trim() && !imageURL.value))
const tooLong = (key: MessageKey) => sourceLength(drafts[key].source) > messageLimits[key]
const dirty = computed(() => {
  if (!ready.value) return false
  const texts = record.value?.texts ?? {}
  return image.value.trim() !== (record.value?.images.welcome ?? '') || messageKeys.some(key => {
    const previous = readMessage(texts, key)
    const next = drafts[key]
    return next.source !== previous.source || Boolean(next.source && next.format !== previous.format)
  })
})
watch(saving, value => emit('busy', value))
watch(dirty, value => emit('dirty', value))

function syncDraft() {
  const stored = record.value
  for (const key of messageKeys) drafts[key] = readMessage(stored?.texts ?? {}, key)
  image.value = stored?.images.welcome ?? ''
  submitted.value = false
}

async function refresh() {
  const keepDraft = needsRead.value
  if (await load() && !keepDraft) syncDraft()
}

async function submit() {
  submitted.value = true
  const invalidMessage = messageKeys.find(tooLong)
  if (invalidMessage || invalidImage.value) active.value = invalidMessage ?? 'welcome'
  else {
    const texts = { ...record.value?.texts }
    const images = { ...record.value?.images }
    for (const key of messageKeys) writeMessage(texts, key, drafts[key])
    if (imageURL.value) images.welcome = imageURL.value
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
        <TabsTrigger v-for="key in messageKeys" :key="key" :value="key" class="message-topic" :disabled="saving">
          {{ copy[key] }}
        </TabsTrigger>
      </TabsList>
      <TabsContent v-for="key in messageKeys" :key="key" :value="key" class="message-topic-panel">
        <MarkdownEditor
          :id="'appearance-' + key" v-model="drafts[key].source" v-model:format="drafts[key].format"
          :label="copy[key]" :locale="locale" :copy="copy" :limit="messageLimits[key]" :disabled="saving || loading"
          :error="submitted && tooLong(key) ? copy.textTooLong : undefined"
        />
        <UiTextField
          v-if="key === 'welcome'" id="appearance-image" v-model="image" type="url" autocomplete="off"
          direction="ltr" :required="false" class="message-image-field"
          :label="copy.image" :hint="copy.imageHint" :disabled="saving || loading"
          :error="submitted && invalidImage ? copy.imageInvalid : undefined"
        >
          <template #icon><PhImage :size="16" /></template>
        </UiTextField>
      </TabsContent>
    </TabsRoot>

    <MessagePreview
      :draft="drafts[active]" :bot-name="botName" :copy="copy" :image-url="active === 'welcome' ? imageURL : undefined"
      :fallback="active === 'welcome' ? copy.defaultWelcome : copy.defaultHelp"
    />
    <footer class="message-actions">
      <p class="appearance-muted" aria-live="polite">{{ dirty ? copy.unsaved : copy.defaults }}</p>
      <UiButton type="submit" :busy="saving" :disabled="loading || needsRead || !dirty">
        <template #icon><PhFloppyDisk :size="16" aria-hidden="true" /></template>{{ copy.saveMessages }}
      </UiButton>
    </footer>
  </form>
</template>
