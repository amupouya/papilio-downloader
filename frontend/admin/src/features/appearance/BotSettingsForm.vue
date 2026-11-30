<script setup lang="ts">
import { computed, onMounted, ref, shallowRef, watch } from 'vue'
import { AdminHttpError } from '../../shared/http/admin'
import { asciiDigits } from '../../shared/locale/digits'
import type { Locale } from '../../shared/preferences'
import UiButton from '../../shared/ui/UiButton.vue'
import UiTextField from '../../shared/ui/UiTextField.vue'
import type { AppearanceGateway, BotSettings } from './contracts'

const props = defineProps<{ botId: number; botName: string; locale: Locale; gateway: AppearanceGateway }>()
const emit = defineEmits<{ busy: [active: boolean]; dirty: [active: boolean] }>()
const copy = computed(() => props.locale === 'fa' ? {
  name: 'نام نمایشی', description: 'توضیحات', mini: 'نشانی HTTPS مینی‌اپ', save: 'ذخیرهٔ تنظیمات',
  deleteAfterSave: 'حذف پیام فایل بعد از تأیید ذخیره',
  phExpiry: 'حذف خودکار پیام فایل‌های PH (ثانیه)',
  phExpiryHint: 'خالی بگذار تا خاموش باشد. فقط روی فایل‌های PH که بعد از این ارسال شوند اثر می‌گذارد.',
  phExpiryInvalid: 'یک عدد صحیح از ۱ تا ۸۶۴۰۰ وارد کن.',
  loading: 'در حال دریافت…', invalid: 'نام را بررسی کن و برای مینی‌اپ نشانی HTTPS وارد کن.',
  unavailable: 'تنظیمات تأیید نشد. بازخوانی کن.', forbidden: 'دسترسی تنظیمات بات را نداری.', saved: 'تنظیمات ذخیره شد.',
} : {
  name: 'Display name', description: 'Description', mini: 'Mini app HTTPS URL', save: 'Save settings',
  deleteAfterSave: 'Delete file messages after the recipient confirms saving',
  phExpiry: 'Auto-delete PH file messages (seconds)',
  phExpiryHint: 'Leave blank to turn it off. Only future PH files are affected.',
  phExpiryInvalid: 'Enter a whole number from 1 to 86400.',
  loading: 'Loading…', invalid: 'Check the display name and use an HTTPS URL for the mini app.',
  unavailable: 'Settings could not be confirmed. Reload and check them.', forbidden: 'You do not have access to bot settings.', saved: 'Settings saved.',
})
const saved = shallowRef<BotSettings>()
const name = ref('')
const description = ref('')
const url = ref('')
const deleteAfterSave = ref(false)
const phExpiry = ref('')
const delay = computed(() => asciiDigits(phExpiry.value).trim())
const phSeconds = computed(() => /^\d+$/.test(delay.value) ? Number(delay.value) : null)
const invalidDelay = computed(() => delay.value !== ''
  && (phSeconds.value === null || phSeconds.value < 1 || phSeconds.value > 86_400))
const issue = ref<'forbidden' | 'invalid' | 'unavailable'>()
const busy = ref(false)
const confirmed = ref(false)
const draft = computed<BotSettings>(() => ({
  name: name.value.trim(), description: description.value.trim() || null,
  mini_app_url: url.value.trim() || null, delete_after_save: deleteAfterSave.value,
  ph_delete_after_seconds: phSeconds.value,
}))
const dirty = computed(() => {
  const current = saved.value
  const next = draft.value
  return !!current && (next.name !== current.name || next.description !== current.description
    || next.mini_app_url !== current.mini_app_url || next.delete_after_save !== current.delete_after_save
    || next.ph_delete_after_seconds !== current.ph_delete_after_seconds || invalidDelay.value)
})
watch(dirty, value => emit('dirty', value))
watch(busy, value => emit('busy', value))
function apply(record: BotSettings) {
  saved.value = record
  name.value = record.name
  description.value = record.description ?? ''
  url.value = record.mini_app_url ?? ''
  deleteAfterSave.value = record.delete_after_save
  phExpiry.value = record.ph_delete_after_seconds === null ? '' : String(record.ph_delete_after_seconds)
}
function handle(error: unknown) {
  const status = error instanceof AdminHttpError ? error.status : undefined
  issue.value = status === 403 ? 'forbidden' : status === 422 ? 'invalid' : 'unavailable'
}
async function load() {
  busy.value = true
  try { apply(await props.gateway.settings(props.botId) ?? {
    name: props.botName, description: null, mini_app_url: null, delete_after_save: false,
    ph_delete_after_seconds: null,
  }) }
  catch (error) { handle(error) }
  finally { busy.value = false }
}
async function submit() {
  if (invalidDelay.value) return
  busy.value = true
  issue.value = undefined
  confirmed.value = false
  try {
    apply(await props.gateway.saveSettings(props.botId, draft.value))
    confirmed.value = true
  } catch (error) { handle(error) }
  finally { busy.value = false }
}
onMounted(load)
</script>

<template>
  <div class="bot-settings-panel">
    <p v-if="busy && !saved" role="status" class="panel-muted">{{ copy.loading }}</p>
    <p v-if="issue" role="alert" class="panel-alert">{{ copy[issue] }}</p>
    <p v-if="confirmed" role="status" class="motion-enter">{{ copy.saved }}</p>
    <form v-if="saved" class="bot-settings-form" @submit.prevent="submit">
      <UiTextField id="bot-display-name" v-model="name" :label="copy.name" type="text" autocomplete="off" :disabled="busy" />
      <UiTextField id="bot-description" v-model="description" :label="copy.description" type="text" autocomplete="off" :disabled="busy" :required="false" />
      <UiTextField id="bot-mini-app-url" v-model="url" :label="copy.mini" type="url" autocomplete="off" direction="ltr" :disabled="busy" :required="false" />
      <label class="delete-after-save">
        <input v-model="deleteAfterSave" type="checkbox" :disabled="busy" />
        {{ copy.deleteAfterSave }}
      </label>
      <UiTextField id="bot-ph-expiry" v-model="phExpiry" :label="copy.phExpiry" type="text" inputmode="numeric"
        autocomplete="off" :digit-locale="locale" :hint="copy.phExpiryHint" :required="false" :disabled="busy"
        :error="invalidDelay ? copy.phExpiryInvalid : undefined" />
      <UiButton type="submit" :busy="busy" :disabled="!dirty || invalidDelay">{{ copy.save }}</UiButton>
    </form>
  </div>
</template>

<style scoped>
.bot-settings-panel, .bot-settings-form { display: grid; gap: .65rem; }
.bot-settings-panel { padding: .6rem .1rem; }
.delete-after-save { display: flex; align-items: center; gap: .45rem; font-size: .84rem; }
.bot-settings-form .ui-button { justify-self: start; }
</style>
