<script setup lang="ts">
import { ref, watch } from 'vue'
import { DialogContent, DialogDescription, DialogOverlay, DialogPortal, DialogRoot, DialogTitle, DialogTrigger } from 'reka-ui'
import { PhKey, PhX } from '@phosphor-icons/vue'
import { asciiDigits } from '../../shared/locale/digits'
import type { Locale } from '../../shared/preferences'
import UiButton from '../../shared/ui/UiButton.vue'
import UiTextField from '../../shared/ui/UiTextField.vue'
import type { BotGateway } from './contracts'
import type { BotCopy } from './locales'

const props = defineProps<{ copy: BotCopy; locale: Locale; gateway: BotGateway }>()
const open = ref(false)
const apiId = ref('')
const apiHash = ref('')
const loading = ref(false)
const saving = ref(false)
const saved = ref(false)
const issue = ref<'botAPIInvalid' | 'botAPIReadFailed' | 'botAPIWriteFailed'>()

watch(open, async (visible, _, cleanup) => {
  apiHash.value = ''
  issue.value = undefined
  saved.value = false
  if (!visible) return
  let closed = false
  cleanup(() => { closed = true })
  apiId.value = ''
  loading.value = true
  try {
    const stored = await props.gateway.readBotAPI()
    if (!closed && stored !== null) apiId.value = String(stored)
  } catch {
    if (!closed) issue.value = 'botAPIReadFailed'
  } finally {
    if (!closed) loading.value = false
  }
})

async function save() {
  if (loading.value || saving.value) return
  const id = asciiDigits(apiId.value).trim()
  const hash = apiHash.value.trim()
  saved.value = false
  if (!/^[1-9][0-9]*$/.test(id) || Number(id) > 2_147_483_647 || !/^[a-f0-9]{32}$/i.test(hash)) {
    issue.value = 'botAPIInvalid'
    return
  }
  issue.value = undefined
  saving.value = true
  try {
    apiId.value = String(await props.gateway.saveBotAPI(Number(id), hash))
    apiHash.value = ''
    saved.value = true
  } catch {
    issue.value = 'botAPIWriteFailed'
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <DialogRoot :open="open" @update:open="value => { if (!saving) open = value }">
    <DialogTrigger as-child>
      <UiButton variant="secondary">
        <template #icon><PhKey :size="16" aria-hidden="true" /></template>
        {{ copy.botAPI }}
      </UiButton>
    </DialogTrigger>
    <DialogPortal>
      <DialogOverlay class="dialog-overlay" />
      <DialogContent class="dialog-sheet">
        <header class="dialog-header">
          <div>
            <DialogTitle class="dialog-title">{{ copy.botAPI }}</DialogTitle>
            <DialogDescription class="dialog-description">{{ copy.botAPIDescription }}</DialogDescription>
          </div>
          <button type="button" class="control icon-control dialog-close" :aria-label="copy.close" :disabled="saving" @click="open = false">
            <PhX :size="18" aria-hidden="true" />
          </button>
        </header>
        <form class="register-form" :aria-busy="loading || saving" novalidate @submit.prevent="save">
          <UiTextField id="telegram-api-id" v-model="apiId" label="API ID" type="text"
            autocomplete="off" inputmode="numeric" direction="ltr" :digit-locale="locale" :disabled="loading || saving" />
          <UiTextField id="telegram-api-hash" v-model="apiHash" label="API Hash" type="password"
            autocomplete="new-password" direction="ltr" :disabled="loading || saving" />
          <Transition name="feedback">
            <p v-if="issue" class="bot-alert" role="alert">{{ copy[issue] }}</p>
            <p v-else-if="saved" class="bot-confirmation" role="status">{{ copy.botAPISaved }}</p>
          </Transition>
          <div class="dialog-actions">
            <UiButton variant="secondary" :disabled="saving" @click="open = false">{{ copy.close }}</UiButton>
            <UiButton type="submit" :busy="saving" :disabled="loading">{{ copy.botAPISave }}</UiButton>
          </div>
        </form>
      </DialogContent>
    </DialogPortal>
  </DialogRoot>
</template>
