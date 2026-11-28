<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { PhKey } from '@phosphor-icons/vue'
import { AdminHttpError } from '../../shared/http/admin'
import type { Locale } from '../../shared/preferences'
import CopyValue from '../../shared/ui/CopyValue.vue'
import UiButton from '../../shared/ui/UiButton.vue'
import UiFileField from '../../shared/ui/UiFileField.vue'
import type { LinkToolsGateway } from './api'

const props = defineProps<{ locale: Locale; gateway: LinkToolsGateway }>()
const copy = computed(() => props.locale === 'fa' ? {
  title: 'نشست یوتیوب', registered: 'نشست ثبت شده', absent: 'هنوز نشستی ثبت نشده', input: 'فایل کوکی Netscape',
  save: 'ثبت فایل', check: 'بررسی وضعیت', copy: 'کپی شناسهٔ نشست', saved: 'نشست ثبت شد.',
  forbidden: 'دسترسی مدیریت نشست یوتیوب را نداری.', invalid: 'فایل کوکی معتبر نیست.', unavailable: 'ارتباط با سرویس نشست ممکن نشد.',
  hint: 'فقط وضعیت ثبت نمایش داده می‌شود. محتوای کوکی نمایش داده نمی‌شود.',
} : {
  title: 'YouTube session', registered: 'Session configured', absent: 'No session configured', input: 'Netscape cookie file',
  save: 'Save cookie file', check: 'Check status', copy: 'Copy session ID', saved: 'Session saved.',
  forbidden: 'You do not have access to manage the YouTube session.', invalid: 'The cookie file is invalid.', unavailable: 'Could not reach the session service.',
  hint: 'Only registration status is displayed. Cookie contents are never shown.',
})
const file = ref<File>()
const configured = ref<boolean>()
const savedId = ref<number>()
const issue = ref<'forbidden' | 'invalid' | 'unavailable'>()
const busy = ref(false)
const controller = new AbortController()
onBeforeUnmount(() => controller.abort())

function handle(error: unknown) {
  if (controller.signal.aborted) return
  const status = error instanceof AdminHttpError ? error.status : undefined
  issue.value = status === 403 ? 'forbidden' : status === 422 ? 'invalid' : 'unavailable'
}
async function read() {
  issue.value = undefined
  busy.value = true
  try { configured.value = await props.gateway.youtubeStatus(controller.signal) }
  catch (error) { handle(error) }
  finally { busy.value = false }
}
async function save() {
  const selected = file.value
  if (!selected) return
  issue.value = undefined
  savedId.value = undefined
  busy.value = true
  try {
    savedId.value = await props.gateway.saveYoutube(await selected.text(), controller.signal)
    configured.value = true
  } catch (error) { handle(error) }
  finally {
    file.value = undefined
    busy.value = false
  }
}
onMounted(read)
</script>

<template>
  <section class="panel-card" aria-labelledby="yt-session-title">
    <header class="panel-card-header"><h2 id="yt-session-title"><PhKey :size="17" aria-hidden="true" /> {{ copy.title }}</h2></header>
    <form class="session-form" @submit.prevent="save">
      <p class="panel-muted">{{ copy.hint }}</p>
      <p v-if="configured !== undefined" class="panel-pill">{{ configured ? copy.registered : copy.absent }}</p>
      <p v-if="issue" role="alert" class="panel-alert">{{ copy[issue] }}</p>
      <p v-if="savedId" role="status">{{ copy.saved }} <CopyValue :value="savedId" :label="copy.copy" :locale="locale" /></p>
      <UiFileField v-if="configured !== undefined && issue !== 'forbidden'" id="yt-cookie-input" v-model="file"
        :locale="locale" :label="copy.input" accept=".txt,text/plain" :disabled="busy" />
      <div class="session-actions">
        <UiButton v-if="configured !== undefined" type="submit" :disabled="!file" :busy="busy">{{ copy.save }}</UiButton>
        <UiButton variant="secondary" :disabled="busy" @click="read">{{ copy.check }}</UiButton>
      </div>
    </form>
  </section>
</template>

<style scoped>
.session-form { display: grid; justify-items: start; gap: .6rem; padding: .8rem; }
.session-form .field { min-inline-size: 0; max-inline-size: 100%; }
.session-form .file-field { inline-size: min(100%, 15rem); }
.session-actions { display: flex; flex-wrap: wrap; gap: .38rem; }
</style>
