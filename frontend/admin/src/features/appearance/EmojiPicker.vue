<script setup lang="ts">
import { computed, ref, shallowRef, useTemplateRef, watch } from 'vue'
import { PhPlay, PhSmiley, PhSparkle } from '@phosphor-icons/vue'
import { AdminHttpError } from '../../shared/http/admin'
import type { Locale } from '../../shared/preferences'
import UiButton from '../../shared/ui/UiButton.vue'
import UiTextField from '../../shared/ui/UiTextField.vue'
import type { AppearanceGateway, EmojiChoice, EmojiPack } from './contracts'
import EmojiMedia from './EmojiMedia.vue'
import StandardEmojiPicker from './StandardEmojiPicker.vue'
import type { AppearanceCopy } from './locales'

const props = defineProps<{
  botId: number
  copy: AppearanceCopy
  locale: Locale
  gateway: AppearanceGateway
  disabled: boolean
  premium: boolean
  currentEmoji: string | null
}>()
const emit = defineEmits<{
  choose: [emoji: string | null]
  chooseCustom: [id: string, image: Blob | undefined]
}>()

const mode = ref<'regular' | 'custom'>('regular')
const packName = ref('')
const pack = shallowRef<EmojiPack>()
const packIssue = ref<'packInvalid' | 'packNotFound' | 'loadFailed' | 'forbidden'>()
const readingPack = ref(false)
const selected = shallowRef<EmojiChoice>()
const image = shallowRef<Blob>()
const loadingImage = ref(false)
const imageIssue = ref(false)
const playerIssue = ref(false)
const stage = useTemplateRef<HTMLElement>('stage')
const digits = computed(() => new Intl.NumberFormat(props.locale))
const selectable = computed(() => pack.value?.kind === 'custom_emoji'
  ? pack.value.items.filter(item => item.customEmojiId !== null) : [])
const animated = (item: EmojiChoice) => item.format === 'tgs' || item.format === 'webm'
const hasMotion = computed(() => image.value?.type === 'application/x-tgsticker' || image.value?.type === 'video/webm')
watch(pack, value => {
  if (value && mode.value === 'custom') stage.value?.scrollIntoView({ block: 'nearest' })
}, { flush: 'post' })

function shortName(input: string) {
  const name = input.trim().replace(/^https:\/\/t\.me\/addemoji\/([^/?#]+)\/?$/i, '$1')
  return /^[A-Za-z][A-Za-z0-9_]{0,63}$/.test(name) ? name : undefined
}

async function loadPack() {
  const name = shortName(packName.value)
  if (!name) {
    packIssue.value = 'packInvalid'
    return
  }
  readingPack.value = true
  packIssue.value = undefined
  selected.value = undefined
  pack.value = undefined
  try {
    pack.value = await props.gateway.emojiPack(props.botId, name)
    selected.value = selectable.value.find(item => item.hasPreview && animated(item)) ?? selectable.value[0]
  } catch (error) {
    const status = error instanceof AdminHttpError ? error.status : undefined
    packIssue.value = status === 404 ? 'packNotFound' : status === 403 ? 'forbidden' : 'loadFailed'
  } finally {
    readingPack.value = false
  }
}

watch([selected, pack, mode], ([item, currentPack, currentMode], _, cleanup) => {
  image.value = undefined
  imageIssue.value = false
  playerIssue.value = false
  loadingImage.value = false
  if (!item?.hasPreview || !currentPack || currentMode !== 'custom') return
  const request = new AbortController()
  cleanup(() => request.abort())
  loadingImage.value = true
  void props.gateway.emojiPreview(props.botId, currentPack.name, item.id, request.signal)
    .then(result => { if (!request.signal.aborted) image.value = result })
    .catch(() => { if (!request.signal.aborted) imageIssue.value = true })
    .finally(() => { if (!request.signal.aborted) loadingImage.value = false })
})

function chooseCustom() {
  const choice = selected.value
  if (choice?.customEmojiId && props.premium) emit('chooseCustom', choice.customEmojiId, image.value)
}

</script>

<template>
  <div class="emoji-picker motion-enter">
    <div class="emoji-modes" role="group" :aria-label="copy.chooseEmoji">
      <UiButton variant="secondary" :aria-pressed="mode === 'regular'" @click="mode = 'regular'">
        <template #icon><PhSmiley :size="15" aria-hidden="true" /></template>{{ copy.regular }}
      </UiButton>
      <UiButton variant="secondary" :aria-pressed="mode === 'custom'" @click="mode = 'custom'">
        <template #icon><PhSparkle :size="15" aria-hidden="true" /></template>{{ copy.custom }}
      </UiButton>
    </div>
    <Transition name="feedback" mode="out-in">
      <StandardEmojiPicker
        v-if="mode === 'regular'" key="regular" :locale="locale" :copy="copy" :gateway="gateway"
        :disabled="disabled" :current-emoji="currentEmoji" @choose="value => emit('choose', value)"
      />
      <div v-else key="custom" class="appearance-fields">
        <form novalidate @submit.prevent="loadPack">
          <UiTextField
            id="appearance-pack" v-model="packName" :label="copy.packName" :hint="copy.packHint"
            type="text" autocomplete="off" direction="ltr" :disabled="readingPack || disabled"
            :error="packIssue === 'packInvalid' ? copy.packInvalid : undefined"
            @update:model-value="packIssue = undefined"
          >
            <template #trailing>
              <UiButton class="emoji-open-pack" variant="secondary" type="submit" :busy="readingPack" :disabled="disabled">{{ copy.openPack }}</UiButton>
            </template>
          </UiTextField>
        </form>
        <p v-if="!premium" class="appearance-muted">{{ copy.browsingOnly }}</p>
        <p v-if="packIssue && packIssue !== 'packInvalid'" class="appearance-error" role="alert">{{ copy[packIssue] }}</p>
        <template v-if="pack">
          <strong class="emoji-pack-title"><bdi>{{ pack.title }}</bdi></strong>
          <p v-if="!selectable.length" class="appearance-muted">{{ copy.packEmpty }}</p>
          <div v-else class="emoji-grid emoji-pack-grid" :aria-label="copy.custom" role="group">
            <button
              v-for="(item, index) in selectable" :key="item.id" type="button"
              class="emoji-choice control icon-control" :aria-pressed="item.id === selected?.id"
              :aria-label="copy.inspectEmoji(item.emoji, digits.format(index + 1))"
              :title="animated(item) ? copy.animated : undefined" :disabled="disabled" @click="selected = item"
            >
              <span v-if="item.emoji">{{ item.emoji }}</span><PhSparkle v-else :size="17" aria-hidden="true" />
              <PhPlay v-if="animated(item)" class="emoji-motion-marker" :size="8" weight="fill" aria-hidden="true" />
            </button>
          </div>
          <div v-if="selected" class="emoji-detail">
            <div ref="stage" class="emoji-stage" :aria-busy="loadingImage">
              <EmojiMedia v-if="image" :key="selected.id" :media="image" :label="copy.preview" :size="48" interactive
                @unavailable="playerIssue = true"
              >
                <span class="emoji-stage-fallback" aria-hidden="true">{{ selected.emoji ?? '✦' }}</span>
              </EmojiMedia>
              <span v-else class="emoji-stage-fallback" aria-hidden="true">{{ selected.emoji ?? '✦' }}</span>
            </div>
            <div class="emoji-detail-copy">
              <strong v-if="!playerIssue && (hasMotion || (loadingImage && animated(selected)))" class="emoji-format">
                <PhPlay :size="11" weight="fill" aria-hidden="true" />{{ copy.animated }}
              </strong>
              <strong v-else-if="image && !playerIssue" class="emoji-format">{{ copy.still }}</strong>
              <p v-if="loadingImage" class="appearance-muted" role="status">{{ copy.loading }}</p>
              <p v-else-if="imageIssue || playerIssue || !selected.hasPreview" class="appearance-muted">{{ copy.emojiPreviewUnavailable }}</p>
              <p v-else-if="image && animated(selected) && !hasMotion" class="appearance-muted">{{ copy.motionUnavailable }}</p>
            </div>
            <UiButton v-if="premium" :disabled="disabled || loadingImage" @click="chooseCustom">{{ copy.selectCustom }}</UiButton>
          </div>
        </template>
      </div>
    </Transition>
  </div>
</template>
