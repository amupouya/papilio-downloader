<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { PhImage, PhPaperPlaneTilt } from '@phosphor-icons/vue'
import UiButton from '../../shared/ui/UiButton.vue'
import UiTextarea from '../../shared/ui/UiTextarea.vue'
import UiTextField from '../../shared/ui/UiTextField.vue'
import type { AppearanceGateway } from './contracts'
import type { AppearanceCopy } from './locales'
import { useAppearanceResource } from './resource'

const props = defineProps<{ botId: number; botName: string; gateway: AppearanceGateway; copy: AppearanceCopy }>()
const emit = defineEmits<{ busy: [value: boolean] }>()
const { record, ready, loading, saving, saved, needsRead, issue, load, save } = useAppearanceResource(
  () => props.gateway.content(props.botId), input => props.gateway.saveContent(props.botId, input),
)

const welcome = ref('')
const help = ref('')
const image = ref('')
const submitted = ref(false)
const brokenImage = ref(false)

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
const welcomeTooLong = computed(() => [...welcome.value].length > 4096)
const helpTooLong = computed(() => [...help.value].length > 4096)
const welcomePreview = computed(() => [...welcome.value].slice(0, 1700).join(''))
watch(imageURL, () => { brokenImage.value = false })
watch(saving, value => emit('busy', value))

function syncDraft() {
  welcome.value = record.value?.texts.welcome ?? ''
  help.value = record.value?.texts.help ?? ''
  image.value = record.value?.images.welcome ?? ''
}

async function refresh() {
  const keepDraft = needsRead.value
  if (await load() && !keepDraft) syncDraft()
}

async function submit() {
  submitted.value = true
  if (invalidImage.value || welcomeTooLong.value || helpTooLong.value) return
  const texts = { ...record.value?.texts }
  const images = { ...record.value?.images }
  if (welcome.value) texts.welcome = welcome.value
  else delete texts.welcome
  if (help.value) texts.help = help.value
  else delete texts.help
  if (imageURL.value) images.welcome = imageURL.value
  else delete images.welcome
  if (await save({ texts, images })) syncDraft()
}

onMounted(refresh)
</script>

<template>
  <p v-if="loading" class="appearance-muted" role="status">{{ copy.loading }}</p>
  <p v-if="saved" class="appearance-success" role="status">{{ copy.messagesSaved }}</p>
  <p v-if="issue" class="appearance-error" role="alert">{{ copy[issue] }}</p>
  <UiButton v-if="needsRead || (!ready && issue)" variant="secondary" :busy="loading" @click="refresh">
    {{ copy.refresh }}
  </UiButton>

  <form v-if="ready" class="appearance-layout motion-enter" novalidate @submit.prevent="submit">
    <section class="appearance-fields">
      <p class="appearance-muted">{{ copy.defaults }}</p>
      <UiTextarea
        id="appearance-welcome" v-model="welcome" :label="copy.welcome" :disabled="saving || loading"
        :error="submitted && welcomeTooLong ? copy.textTooLong : undefined"
      />
      <UiTextarea
        id="appearance-help" v-model="help" :label="copy.help" :disabled="saving || loading"
        :error="submitted && helpTooLong ? copy.textTooLong : undefined"
      />
      <UiTextField
        id="appearance-image" v-model="image" type="url" autocomplete="off" direction="ltr" :required="false"
        :label="copy.image" :hint="copy.imageHint" :disabled="saving || loading"
        :error="submitted && invalidImage ? copy.imageInvalid : undefined"
      >
        <template #icon><PhImage :size="18" /></template>
      </UiTextField>
      <UiButton class="appearance-save" type="submit" :busy="saving" :disabled="loading || needsRead">
        {{ copy.saveMessages }}
      </UiButton>
    </section>

    <section class="appearance-preview" :aria-label="copy.welcomePreview">
      <h3>{{ copy.welcomePreview }}</h3>
      <div class="appearance-message">
        <div class="appearance-peer">
          <span class="appearance-avatar"><PhPaperPlaneTilt :size="17" weight="duotone" aria-hidden="true" /></span>
          <strong><bdi>{{ botName }}</bdi></strong>
        </div>
        <img
          v-if="imageURL && !brokenImage" :key="imageURL" class="appearance-image" :src="imageURL"
          alt="" loading="lazy" referrerpolicy="no-referrer" @error="brokenImage = true"
        >
        <p v-else-if="brokenImage" class="appearance-muted">{{ copy.imageUnavailable }}</p>
        <p v-if="welcomePreview" class="appearance-message-text" dir="auto">{{ welcomePreview }}</p>
        <p v-else class="appearance-muted">{{ copy.defaultWelcome }}</p>
      </div>
    </section>
  </form>
</template>
