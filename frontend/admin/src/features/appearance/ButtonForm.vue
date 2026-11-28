<script setup lang="ts">
import { computed, onMounted, ref, shallowRef, watch } from 'vue'
import { PhCheckCircle, PhMagnifyingGlass, PhSparkle } from '@phosphor-icons/vue'
import type { Locale } from '../../shared/preferences'
import UiButton from '../../shared/ui/UiButton.vue'
import UiSelect from '../../shared/ui/UiSelect.vue'
import type { AppearanceGateway, ButtonCapability, ButtonSettings, ButtonSpec, ButtonStyle } from './contracts'
import EmojiPicker from './EmojiPicker.vue'
import EmojiMedia from './EmojiMedia.vue'
import type { AppearanceCopy } from './locales'
import { useAppearanceResource } from './resource'
import { buttonTitle } from './button-catalog'

const props = defineProps<{ botId: number; gateway: AppearanceGateway; copy: AppearanceCopy; locale: Locale; spec: ButtonSpec }>()
const emit = defineEmits<{ busy: [value: boolean]; dirty: [value: boolean] }>()
const { record, ready, loading, saving, saved, needsRead, issue, load, save } = useAppearanceResource(
  () => props.gateway.button(props.botId, props.spec.key), input => props.gateway.saveButton(props.botId, props.spec.key, input),
)
const nativeStyle = computed(() => record.value ? record.value.style ?? 'default' : props.spec.defaultStyle ?? 'default')
const style = ref(props.spec.defaultStyle ?? 'default')
const emoji = ref<string | null>(null)
const customEmoji = ref<string | null>(null)
const capability = shallowRef<ButtonCapability>()
const effective = shallowRef<ButtonSettings | null>()
const previewIssue = ref(false)
const readingPreview = ref(false)
const picker = ref(false)
const customMedia = shallowRef<{ id: string; image: Blob }>()
const customImage = computed(() => customMedia.value?.id === customEmoji.value ? customMedia.value?.image : undefined)
const dirty = computed(() => ready.value && (
  style.value !== nativeStyle.value
  || emoji.value !== (record.value?.emoji ?? null)
  || customEmoji.value !== (record.value?.customEmojiId ?? null)
))
const hasPremium = computed(() => capability.value?.connected === true && capability.value.premium === true)
const premiumCopy = computed(() => hasPremium.value ? props.copy.premiumReady
  : capability.value?.connected === false || capability.value?.premium === false
    ? props.copy.premiumUnavailable : props.copy.premiumUnknown)
const colors = computed(() => [
  { value: 'default', label: props.copy.defaultColor },
  { value: 'primary', label: props.copy.primary },
  { value: 'success', label: props.copy.success },
  { value: 'danger', label: props.copy.danger },
])
watch(saving, value => emit('busy', value))
watch(dirty, value => emit('dirty', value))
watch([customEmoji, hasPremium], ([id, premium], _, cleanup) => {
  if (!id || !premium || customMedia.value?.id === id) return
  const request = new AbortController()
  cleanup(() => request.abort())
  void props.gateway.customPreview(props.botId, id, request.signal)
    .then(image => { if (!request.signal.aborted) customMedia.value = { id, image } })
    .catch(() => undefined)
})

function syncDraft() {
  const stored = record.value
  style.value = nativeStyle.value
  emoji.value = stored?.emoji ?? null
  customEmoji.value = stored?.customEmojiId ?? null
}

async function refreshCapability() {
  try {
    capability.value = await props.gateway.capability(props.botId)
  } catch {
    capability.value = undefined
  }
}

async function refreshPreview() {
  readingPreview.value = true
  previewIssue.value = false
  try {
    effective.value = await props.gateway.effectiveButton(props.botId, props.spec.key)
  } catch {
    effective.value = undefined
    previewIssue.value = true
  } finally {
    readingPreview.value = false
  }
}

async function refresh() {
  const keepDraft = needsRead.value
  const capabilityRead = refreshCapability()
  if (await load()) {
    if (!keepDraft) syncDraft()
    if (record.value) await refreshPreview()
    else effective.value = null
  }
  await capabilityRead
}

async function submit() {
  const color = style.value
  const selected: ButtonStyle | null = color === 'primary' || color === 'success' || color === 'danger' ? color : null
  if (await save({ style: selected, emoji: emoji.value, customEmojiId: customEmoji.value })) {
    syncDraft()
    await refreshPreview()
  }
}

function chooseEmoji(value: string | null) {
  emoji.value = value
}

function chooseCustom(id: string, thumbnail: Blob | undefined) {
  customMedia.value = thumbnail ? { id, image: thumbnail } : undefined
  customEmoji.value = id
  picker.value = false
}

function clearCustom() {
  customEmoji.value = null
  customMedia.value = undefined
}

onMounted(refresh)
</script>

<template>
  <p v-if="loading" class="appearance-muted" role="status">{{ copy.loading }}</p>
  <p v-if="saved && !dirty" class="appearance-success" role="status">{{ copy.buttonSaved }}</p>
  <p v-if="issue" class="appearance-error" role="alert">{{ copy[issue] }}</p>
  <UiButton v-if="needsRead || (!ready && issue)" variant="secondary" :busy="loading" @click="refresh">
    {{ copy.refresh }}
  </UiButton>

  <div v-if="ready" class="appearance-layout appearance-button-layout motion-enter">
    <section class="appearance-fields">
      <form class="appearance-fields" @submit.prevent="submit">
        <div class="field">
          <span class="appearance-label">{{ copy.color }}</span>
          <UiSelect v-model="style" :label="copy.color" :options="colors" :disabled="saving || loading" :dir="locale === 'fa' ? 'rtl' : 'ltr'" />
        </div>
        <p class="appearance-muted">{{ premiumCopy }}</p>
        <div class="appearance-actions">
          <UiButton variant="secondary" :disabled="saving || loading" :aria-expanded="picker" aria-controls="appearance-emoji" @click="picker = !picker">
            <template #icon><PhSparkle :size="15" aria-hidden="true" /></template>
            {{ copy.chooseEmoji }}
          </UiButton>
          <UiButton v-if="customEmoji" variant="secondary" :disabled="saving || loading" @click="clearCustom">{{ copy.removeCustom }}</UiButton>
          <UiButton type="submit" class="appearance-save" :busy="saving" :disabled="loading || needsRead || readingPreview || !dirty">{{ copy.saveButton }}</UiButton>
        </div>
      </form>

      <div v-if="picker" id="appearance-emoji">
        <EmojiPicker
          :bot-id="botId" :gateway="gateway" :copy="copy" :locale="locale" :disabled="saving || loading"
          :premium="hasPremium" :current-emoji="emoji" @choose="chooseEmoji" @choose-custom="chooseCustom"
        />
      </div>
    </section>

    <section class="appearance-preview" :aria-label="copy.preview">
      <h3>{{ copy.preview }}</h3>
      <div class="appearance-message">
        <span class="appearance-key" :data-color="style">
          <template v-if="customEmoji && hasPremium">
            <EmojiMedia v-if="customImage" :media="customImage" :label="copy.customSelected" :size="23">
              <span aria-hidden="true">{{ emoji ?? spec.defaultEmoji }}</span>
            </EmojiMedia>
            <span v-else aria-hidden="true">{{ emoji ?? spec.defaultEmoji }}</span>
          </template>
          <span v-else aria-hidden="true">{{ emoji ?? spec.defaultEmoji }}</span>
          {{ buttonTitle(spec.key, locale) }}
        </span>
        <p v-if="customEmoji" class="appearance-muted"><bdi>{{ copy.customId(customEmoji) }}</bdi></p>
        <p v-if="customEmoji && emoji" class="appearance-muted">{{ copy.regular }} <bdi>{{ emoji }}</bdi></p>
        <p v-if="previewIssue" class="appearance-error" role="alert">{{ copy.previewFailed }}</p>
        <div v-else-if="effective" class="appearance-effective">
          <PhCheckCircle :size="17" aria-hidden="true" />
          <span>{{ copy.savedAppearance }}</span>
          <bdi>{{ effective.customEmojiId ? copy.customSelected : (effective.emoji ?? spec.defaultEmoji) }}</bdi>
        </div>
        <UiButton v-if="previewIssue" variant="secondary" :busy="readingPreview" @click="refreshPreview">{{ copy.refresh }}</UiButton>
      </div>
    </section>
  </div>
</template>
