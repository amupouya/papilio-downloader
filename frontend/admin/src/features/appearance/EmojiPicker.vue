<script setup lang="ts">
import { computed, onMounted, ref, shallowRef, watch } from 'vue'
import { PhSparkle } from '@phosphor-icons/vue'
import { AdminHttpError } from '../../shared/http/admin'
import type { Locale } from '../../shared/preferences'
import UiButton from '../../shared/ui/UiButton.vue'
import UiTextField from '../../shared/ui/UiTextField.vue'
import type { AppearanceGateway, EmojiChoice, EmojiPack } from './contracts'
import { useObjectImage } from './image-url'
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
const standard = shallowRef<readonly string[]>()
const readingStandard = ref(false)
const standardIssue = ref<'loadFailed' | 'forbidden'>()
const packName = ref('')
const pack = shallowRef<EmojiPack>()
const packIssue = ref<'packInvalid' | 'packNotFound' | 'loadFailed' | 'forbidden'>()
const readingPack = ref(false)
const selected = shallowRef<EmojiChoice>()
const image = shallowRef<Blob>()
const imageURL = useObjectImage(image)
const loadingImage = ref(false)
const imageIssue = ref(false)
const digits = computed(() => new Intl.NumberFormat(props.locale))
const selectable = computed(() => pack.value?.kind === 'custom_emoji'
  ? pack.value.items.filter(item => item.customEmojiId !== null) : [])

async function loadStandard() {
  readingStandard.value = true
  standardIssue.value = undefined
  try {
    standard.value = await props.gateway.standardEmoji()
  } catch (error) {
    standardIssue.value = error instanceof AdminHttpError && error.status === 403 ? 'forbidden' : 'loadFailed'
  } finally {
    readingStandard.value = false
  }
}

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
  } catch (error) {
    const status = error instanceof AdminHttpError ? error.status : undefined
    packIssue.value = status === 404 ? 'packNotFound' : status === 403 ? 'forbidden' : 'loadFailed'
  } finally {
    readingPack.value = false
  }
}

watch([selected, pack], ([item, currentPack], _, cleanup) => {
  image.value = undefined
  imageIssue.value = false
  loadingImage.value = false
  if (!item?.hasPreview || !currentPack) return
  const request = new AbortController()
  cleanup(() => request.abort())
  loadingImage.value = true
  void props.gateway.emojiPreview(props.botId, currentPack.name, item.id, request.signal)
    .then(result => { if (!request.signal.aborted) image.value = result })
    .catch(() => { if (!request.signal.aborted) imageIssue.value = true })
    .finally(() => { if (!request.signal.aborted) loadingImage.value = false })
})

watch(() => props.premium, premium => { if (!premium) mode.value = 'regular' })

function chooseCustom() {
  const choice = selected.value
  if (choice?.customEmojiId && props.premium) emit('chooseCustom', choice.customEmojiId, image.value)
}

onMounted(loadStandard)
</script>

<template>
  <div class="emoji-picker motion-enter">
    <div v-if="premium" class="emoji-modes" role="group" :aria-label="copy.chooseEmoji">
      <UiButton variant="secondary" :aria-pressed="mode === 'regular'" @click="mode = 'regular'">{{ copy.regular }}</UiButton>
      <UiButton variant="secondary" :aria-pressed="mode === 'custom'" @click="mode = 'custom'">{{ copy.custom }}</UiButton>
    </div>
    <Transition name="feedback" mode="out-in">
      <div v-if="mode === 'regular'" key="regular" class="appearance-fields">
        <p v-if="readingStandard" class="appearance-muted" role="status">{{ copy.loading }}</p>
        <p v-if="standardIssue" class="appearance-error" role="alert">{{ copy[standardIssue] }}</p>
        <UiButton v-if="standardIssue" variant="secondary" :busy="readingStandard" @click="loadStandard">{{ copy.refresh }}</UiButton>
        <div v-if="standard?.length" class="emoji-grid" :aria-label="copy.regular" role="group">
          <button
            v-for="(option, index) in standard" :key="`${option}-${index}`" type="button"
            class="emoji-choice control icon-control" :aria-label="option" :aria-pressed="option === currentEmoji"
            :disabled="disabled" @click="emit('choose', option)"
          >{{ option }}</button>
        </div>
        <UiButton variant="secondary" :disabled="disabled" @click="emit('choose', null)">{{ copy.noEmoji }}</UiButton>
      </div>
      <div v-else key="custom" class="appearance-fields">
        <form class="appearance-fields" novalidate @submit.prevent="loadPack">
          <UiTextField
            id="appearance-pack" v-model="packName" :label="copy.packName" :hint="copy.packHint"
            type="text" autocomplete="off" direction="ltr" :disabled="readingPack || disabled"
            :error="packIssue === 'packInvalid' ? copy.packInvalid : undefined"
            @update:model-value="packIssue = undefined"
          />
          <UiButton variant="secondary" type="submit" :busy="readingPack" :disabled="disabled">{{ copy.openPack }}</UiButton>
        </form>
        <p v-if="packIssue && packIssue !== 'packInvalid'" class="appearance-error" role="alert">{{ copy[packIssue] }}</p>
        <template v-if="pack">
          <strong><bdi>{{ pack.title }}</bdi></strong>
          <p v-if="!selectable.length" class="appearance-muted">{{ copy.packEmpty }}</p>
          <div v-else class="emoji-grid" :aria-label="copy.custom" role="group">
            <button
              v-for="(item, index) in selectable" :key="item.id" type="button"
              class="emoji-choice control icon-control" :aria-pressed="item.id === selected?.id"
              :aria-label="copy.inspectEmoji(item.emoji, digits.format(index + 1))"
              :disabled="disabled" @click="selected = item"
            ><span v-if="item.emoji">{{ item.emoji }}</span><PhSparkle v-else :size="18" aria-hidden="true" /></button>
          </div>
          <div v-if="selected" class="emoji-detail">
            <img v-if="imageURL" :src="imageURL" :alt="copy.preview" width="52" height="52">
            <p v-else-if="loadingImage" class="appearance-muted" role="status">{{ copy.loading }}</p>
            <p v-else-if="imageIssue || !selected.hasPreview" class="appearance-muted">{{ copy.imageUnavailable }}</p>
            <UiButton variant="secondary" :disabled="disabled || loadingImage" @click="chooseCustom">{{ copy.selectCustom }}</UiButton>
          </div>
          <p v-else-if="selectable.length" class="appearance-muted">{{ copy.pickCustom }}</p>
        </template>
      </div>
    </Transition>
  </div>
</template>
