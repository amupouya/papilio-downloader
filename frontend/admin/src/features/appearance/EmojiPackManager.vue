<script setup lang="ts">
import { computed, onBeforeUnmount, ref, shallowRef, watch } from 'vue'
import { AdminHttpError } from '../../shared/http/admin'
import { isId } from '../../shared/http/pages'
import { asciiDigits } from '../../shared/locale/digits'
import type { Locale } from '../../shared/preferences'
import CopyValue from '../../shared/ui/CopyValue.vue'
import UiButton from '../../shared/ui/UiButton.vue'
import UiFileField from '../../shared/ui/UiFileField.vue'
import UiSelect from '../../shared/ui/UiSelect.vue'
import UiTextField from '../../shared/ui/UiTextField.vue'
import type { AppearanceGateway, EmojiPackChange } from './contracts'

const props = defineProps<{ gateway: AppearanceGateway; botId: number; locale: Locale }>()
const emit = defineEmits<{ busy: [active: boolean]; dirty: [active: boolean] }>()
const copy = computed(() => props.locale === 'fa' ? {
  operation: 'عملیات بسته', create: 'ساخت بسته', add: 'افزودن به بسته', name: 'نام بسته در تلگرام', title: 'عنوان بسته',
  kind: 'نوع بسته', regular: 'استیکر', custom: 'ایموجی سفارشی', fallback: 'ایموجی نماینده', file: 'تصویر PNG یا WebP',
  submit: 'ارسال درخواست', lookup: 'شناسهٔ عملیات', status: 'بررسی وضعیت', copy: 'کپی شناسهٔ عملیات',
  queued: 'در صف', running: 'در حال اجرا', applied: 'در تلگرام اعمال شد', rejected: 'تلگرام درخواست را نپذیرفت', unconfirmed: 'نتیجهٔ تلگرام تأیید نشد',
  invalid: 'ورودی پذیرفته نشد. نام بسته و تصویر را بررسی کن.', unavailable: 'عملیات تأیید نشد.', forbidden: 'دسترسی مدیریت بسته را نداری.',
} : {
  operation: 'Pack operation', create: 'Create pack', add: 'Add to a pack', name: 'Telegram pack name', title: 'Pack title',
  kind: 'Pack type', regular: 'Sticker', custom: 'Custom emoji', fallback: 'Fallback emoji', file: 'PNG or WebP image',
  submit: 'Submit request', lookup: 'Operation ID', status: 'Check status', copy: 'Copy operation ID',
  queued: 'Queued', running: 'Running', applied: 'Applied in Telegram', rejected: 'Telegram rejected the change', unconfirmed: 'Telegram result unconfirmed',
  invalid: 'Check the pack name and image. The input was rejected.', unavailable: 'The operation could not be confirmed.', forbidden: 'You do not have access to manage packs.',
})
const operation = ref('create')
const name = ref('')
const title = ref('')
const kind = ref<'regular' | 'custom_emoji'>('custom_emoji')
const fallback = ref('')
const file = ref<File>()
const lookup = ref('')
const change = shallowRef<EmojiPackChange>()
const busy = ref<'submit' | 'lookup'>()
const error = ref<'invalid' | 'unavailable' | 'forbidden'>()
const controller = new AbortController()
const pending = computed(() => change.value?.status === 'queued' || change.value?.status === 'running')
const operations = computed(() => [{ value: 'create', label: copy.value.create }, { value: 'add', label: copy.value.add }])
const kinds = computed(() => [{ value: 'custom_emoji', label: copy.value.custom }, { value: 'regular', label: copy.value.regular }])
watch([name, title, fallback, file], () => emit('dirty', !!(name.value || title.value || fallback.value || file.value)))
watch(busy, value => emit('busy', Boolean(value)))
onBeforeUnmount(() => controller.abort())

function handle(failure: unknown) {
  if (controller.signal.aborted) return
  const status = failure instanceof AdminHttpError ? failure.status : undefined
  error.value = status === 403 ? 'forbidden' : status === 413 || status === 415 || status === 422 ? 'invalid' : 'unavailable'
}
async function submit() {
  if (!file.value || busy.value || pending.value) return
  busy.value = 'submit'
  error.value = undefined
  const asset = { file: file.value, fallback: fallback.value.trim() }
  try {
    change.value = operation.value === 'create'
      ? await props.gateway.createPack(props.botId, { ...asset, name: name.value.trim(), title: title.value.trim(), kind: kind.value }, controller.signal)
      : await props.gateway.addPackItem(props.botId, name.value.trim(), asset, controller.signal)
    lookup.value = String(change.value.id)
    file.value = undefined
    name.value = ''
    title.value = ''
    fallback.value = ''
  } catch (failure) { handle(failure) }
  finally { busy.value = undefined }
}
async function refresh() {
  const id = Number(asciiDigits(lookup.value).trim())
  error.value = undefined
  if (!isId(id)) {
    error.value = 'invalid'
    return
  }
  busy.value = 'lookup'
  try { change.value = await props.gateway.packChange(props.botId, id, controller.signal) }
  catch (failure) { handle(failure) }
  finally { busy.value = undefined }
}
</script>

<template>
  <div class="pack-management">
    <p v-if="error" class="panel-alert" role="alert">{{ copy[error] }}</p>
    <form class="pack-form" @submit.prevent="submit">
      <div><UiSelect v-model="operation" :label="copy.operation" :options="operations" :disabled="!!busy" :dir="locale === 'fa' ? 'rtl' : 'ltr'" /></div>
      <UiTextField id="pack-name" v-model="name" :label="copy.name" type="text" autocomplete="off" direction="ltr" />
      <template v-if="operation === 'create'">
        <UiTextField id="pack-title" v-model="title" :label="copy.title" type="text" autocomplete="off" />
        <div><UiSelect v-model="kind" :label="copy.kind" :options="kinds" :dir="locale === 'fa' ? 'rtl' : 'ltr'" /></div>
      </template>
      <UiTextField id="pack-fallback" v-model="fallback" :label="copy.fallback" type="text" autocomplete="off" />
      <UiFileField id="pack-file" v-model="file" :locale="locale" :label="copy.file" accept="image/png,image/webp" :disabled="!!busy || pending" />
      <UiButton type="submit" :busy="busy === 'submit'" :disabled="!file || !!busy || pending">{{ copy.submit }}</UiButton>
    </form>
    <form class="panel-toolbar pack-lookup" @submit.prevent="refresh">
      <UiTextField id="pack-change-id" v-model="lookup" :label="copy.lookup" type="text" inputmode="numeric" autocomplete="off" direction="ltr" />
      <UiButton type="submit" variant="secondary" :busy="busy === 'lookup'" :disabled="!!busy">{{ copy.status }}</UiButton>
    </form>
    <p v-if="change" role="status" class="panel-message motion-enter">{{ copy[change.status] }} <CopyValue :value="change.id" :locale="locale" :label="copy.copy" /></p>
  </div>
</template>

<style scoped>
.pack-form { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); align-items: end; gap: .55rem .7rem; padding: .5rem .2rem; }
.pack-form .ui-button { justify-self: start; }
.pack-lookup { border-block-start: 1px solid var(--line); margin-block: .5rem 0; padding: .6rem .2rem .25rem; }
@media (max-width: 580px) { .pack-form { grid-template-columns: 1fr; } }
</style>
