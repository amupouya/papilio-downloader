<script setup lang="ts">
import { PhBrowsers, PhCopy, PhMoon, PhSquaresFour, PhSun, PhRows } from '@phosphor-icons/vue'
import { computed, onMounted, ref, shallowRef, useTemplateRef, watch } from 'vue'
import { AdminHttpError } from '../../shared/http/admin'
import type { Locale } from '../../shared/preferences'
import UiButton from '../../shared/ui/UiButton.vue'
import UiTextField from '../../shared/ui/UiTextField.vue'
import type { BotImageGateway } from '../bot-images/api'
import BotImageField from '../bot-images/BotImageField.vue'
import { useBotImage } from '../bot-images/draft'
import { botImageCopy } from '../bot-images/locales'
import { isColor, type MiniAppAppearanceGateway, type MiniAppBranding, type MiniAppTemplate } from './api'
import BrandColorField from './BrandColorField.vue'
import { miniAppCopy } from './locales'
import './styles.css'

const props = defineProps<{ botId: number; botUsername: string | null; locale: Locale; gateway: MiniAppAppearanceGateway; imageGateway: BotImageGateway }>()
const emit = defineEmits<{ busy: [active: boolean]; dirty: [active: boolean] }>()
const copy = computed(() => miniAppCopy[props.locale])
const templates = [
  { id: 'focus', icon: PhSquaresFour },
  { id: 'studio', icon: PhBrowsers },
  { id: 'compact', icon: PhRows },
] as const
const { reference, file, preview, issue: imageIssue, reset, choose, upload } = useBotImage(props.botId, props.imageGateway)
const saved = shallowRef<MiniAppBranding>()
const frame = useTemplateRef<HTMLIFrameElement>('frame')
const template = ref<MiniAppTemplate>('focus')
const name = ref('')
const tagline = ref('')
const accent = ref('')
const light = ref('')
const dark = ref('')
const theme = ref<'light' | 'dark'>('dark')
const busy = ref(false)
const confirmed = ref(false)
const copied = ref(false)
const issue = ref<'invalid' | 'forbidden' | 'unavailable'>()
const launch = new URL('/mini-app/', window.location.origin)
launch.searchParams.set('bot_id', String(props.botId))
if (props.botUsername) launch.searchParams.set('bot', props.botUsername)
const launchUrl = launch.href
const draft = computed<MiniAppBranding>(() => ({
  template: template.value,
  brand_name: name.value.trim() || null,
  tagline: tagline.value.trim() || null,
  accent: accent.value.trim() || null,
  light_background: light.value.trim() || null,
  dark_background: dark.value.trim() || null,
  logo: reference.value || null,
}))
const dirty = computed(() => !!saved.value && (!!file.value || JSON.stringify(saved.value) !== JSON.stringify(draft.value)))
const valid = computed(() => Array.from(name.value.trim()).length <= 40 && Array.from(tagline.value.trim()).length <= 100
  && [draft.value.accent, draft.value.light_background, draft.value.dark_background].every(color => color === null || isColor(color)))

function syncPreview() {
  frame.value?.contentWindow?.postMessage({
    type: 'papilio:miniapp-preview:v1',
    branding: draft.value,
    logo: preview.value,
    locale: props.locale,
    theme: theme.value,
  }, window.location.origin)
}

watch([draft, preview, theme, () => props.locale], syncPreview, { flush: 'post' })
watch(dirty, value => emit('dirty', value))
watch(busy, value => emit('busy', value))

function apply(record: MiniAppBranding) {
  saved.value = record
  template.value = record.template
  name.value = record.brand_name ?? ''
  tagline.value = record.tagline ?? ''
  accent.value = record.accent ?? ''
  light.value = record.light_background ?? ''
  dark.value = record.dark_background ?? ''
  reset(record.logo ?? '')
}

function failed(error: unknown) {
  const status = error instanceof AdminHttpError ? error.status : undefined
  issue.value = status === 403 ? 'forbidden' : status === 400 || status === 422 ? 'invalid' : 'unavailable'
}

async function load() {
  busy.value = true
  issue.value = undefined
  try {
    apply(await props.gateway.branding(props.botId))
  } catch (error) {
    failed(error)
  } finally {
    busy.value = false
  }
}

async function save() {
  if (busy.value || !dirty.value || !valid.value) return
  busy.value = true
  issue.value = undefined
  confirmed.value = false
  try {
    if (await upload()) {
      apply(await props.gateway.saveBranding(props.botId, draft.value))
      confirmed.value = true
    }
  } catch (error) {
    failed(error)
  } finally {
    busy.value = false
  }
}

async function copyLaunchUrl() {
  try {
    await navigator.clipboard.writeText(launchUrl)
    copied.value = true
  } catch {
    const field = document.getElementById('miniapp-launch-url') as HTMLInputElement | null
    field?.select()
  }
}

onMounted(load)
</script>

<template>
  <section class="miniapp-appearance" :aria-label="copy.title">
    <form v-if="saved" class="appearance-fields" @submit.prevent="save">
      <fieldset class="miniapp-choice" :disabled="busy">
        <legend>{{ copy.templates }}</legend>
        <div>
          <button v-for="option in templates" :key="option.id" class="control" type="button"
            :aria-pressed="template === option.id" @click="template = option.id">
            <component :is="option.icon" :size="16" aria-hidden="true" />{{ copy[option.id] }}
          </button>
        </div>
      </fieldset>
      <UiTextField id="miniapp-brand-name" v-model="name" type="text" :label="copy.brand"
        autocomplete="off" direction="auto" :required="false" :disabled="busy" />
      <UiTextField id="miniapp-brand-tagline" v-model="tagline" type="text" :label="copy.tagline"
        autocomplete="off" direction="auto" :required="false" :disabled="busy" />
      <BotImageField :locale="locale" :title="copy.logo" :input-label="copy.upload" :has-image="!!reference"
        :name="file?.name" :disabled="busy" :upload-error="imageIssue && botImageCopy[locale][imageIssue]"
        @choose="choose" @clear="reset()" />
      <div class="miniapp-colors">
        <BrandColorField id="miniapp-accent" v-model="accent" :label="copy.accent"
          :disabled="busy" :default-label="copy.defaultColor" />
        <BrandColorField id="miniapp-light" v-model="light" :label="copy.lightBackground"
          :disabled="busy" :default-label="copy.defaultColor" />
        <BrandColorField id="miniapp-dark" v-model="dark" :label="copy.darkBackground"
          :disabled="busy" :default-label="copy.defaultColor" />
      </div>
      <p v-if="issue || !valid" role="alert" class="appearance-error">{{ issue ? copy[issue] : copy.invalid }}</p>
      <p v-else-if="confirmed && !dirty" role="status" class="appearance-success">{{ copy.saved }}</p>
      <UiButton class="appearance-save" type="submit" :busy="busy" :disabled="!dirty || !valid">{{ copy.save }}</UiButton>
      <div class="field miniapp-launch">
        <label for="miniapp-launch-url">{{ copy.url }}</label>
        <div class="control field-control">
          <input id="miniapp-launch-url" dir="ltr" readonly :value="launchUrl" aria-describedby="miniapp-url-hint">
          <button type="button" class="miniapp-copy" :title="copy.copyUrl" :aria-label="copy.copyUrl" @click="copyLaunchUrl">
            <PhCopy :size="16" aria-hidden="true" />
          </button>
        </div>
        <p id="miniapp-url-hint" class="field-hint">{{ copy.useUrl }}</p>
        <p v-if="copied" role="status" class="field-hint">{{ copy.copied }}</p>
      </div>
    </form>
    <div v-else>
      <p v-if="busy" role="status" class="appearance-muted">{{ copy.loading }}</p>
      <div v-else-if="issue" class="appearance-actions">
        <p role="alert" class="appearance-error">{{ copy[issue] }}</p>
        <UiButton v-if="issue !== 'forbidden'" variant="secondary" @click="load">{{ copy.retry }}</UiButton>
      </div>
    </div>
    <aside class="appearance-preview miniapp-stage">
      <header>
        <h3>{{ copy.preview }}</h3>
        <div class="miniapp-theme" role="group" :aria-label="copy.preview">
          <button type="button" class="control icon-control" :aria-label="copy.light" :title="copy.light"
            :aria-pressed="theme === 'light'" @click="theme = 'light'"><PhSun :size="15" aria-hidden="true" /></button>
          <button type="button" class="control icon-control" :aria-label="copy.dark" :title="copy.dark"
            :aria-pressed="theme === 'dark'" @click="theme = 'dark'"><PhMoon :size="15" aria-hidden="true" /></button>
        </div>
      </header>
      <iframe ref="frame" src="/mini-app/?preview=1" :title="copy.preview" @load="syncPreview"></iframe>
    </aside>
  </section>
</template>
