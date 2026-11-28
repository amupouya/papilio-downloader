<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, shallowRef } from 'vue'
import { PhHardDrives } from '@phosphor-icons/vue'
import { readIssue } from '../../shared/http/pages'
import type { Locale } from '../../shared/preferences'
import UiButton from '../../shared/ui/UiButton.vue'
import UiSelect from '../../shared/ui/UiSelect.vue'
import type { StorageDestination, StorageGateway } from './api'

const props = defineProps<{ gateway: StorageGateway; locale: Locale }>()
const copy = computed(() => props.locale === 'fa'
  ? { title: 'مقصد ذخیره‌سازی', select: 'مقصد', local: 'دیسک محلی', s3: 'فضای S3', save: 'ذخیرهٔ مقصد', absent: 'مقصدی ثبت نشده.', saved: 'مقصد ذخیره شد.', loading: 'در حال دریافت…', forbidden: 'دسترسی تغییر یا مشاهدهٔ مقصد را نداری.', unavailable: 'ارتباط با تنظیمات ذخیره‌سازی ممکن نشد.', hint: 'این تنظیم روی فایل‌های بعدی اعمال می‌شود.' }
  : { title: 'Storage destination', select: 'Destination', local: 'Local disk', s3: 'S3 storage', save: 'Save destination', absent: 'No destination has been saved.', saved: 'Destination saved.', loading: 'Loading…', forbidden: 'You do not have access to the destination settings.', unavailable: 'Could not reach the storage settings.', hint: 'This setting applies to future files.' })
const options = computed(() => [{ value: 'local', label: copy.value.local }, { value: 's3', label: copy.value.s3 }])
const record = shallowRef<StorageDestination | null>()
const target = ref('local')
const busy = ref(false)
const saved = ref(false)
const issue = ref<ReturnType<typeof readIssue>>()
const controller = new AbortController()

async function read() {
  busy.value = true
  try {
    record.value = await props.gateway.destination(controller.signal)
    target.value = record.value?.backend ?? 'local'
  } catch (error) {
    if (!controller.signal.aborted) issue.value = readIssue(error)
  } finally { busy.value = false }
}

async function save() {
  busy.value = true
  saved.value = false
  issue.value = undefined
  try {
    record.value = await props.gateway.saveDestination(target.value, controller.signal)
    saved.value = true
  } catch (error) {
    if (!controller.signal.aborted) issue.value = readIssue(error)
  } finally { busy.value = false }
}
onMounted(read)
onBeforeUnmount(() => controller.abort())
</script>

<template>
  <section class="panel-card" aria-labelledby="storage-destination">
    <header class="panel-card-header"><h2 id="storage-destination"><PhHardDrives :size="17" aria-hidden="true" /> {{ copy.title }}</h2></header>
    <p v-if="issue" class="panel-alert" role="alert">{{ copy[issue] }}</p>
    <p v-else-if="busy && record === undefined" class="panel-message" role="status">{{ copy.loading }}</p>
    <form v-if="record !== undefined" class="destination-form" @submit.prevent="save">
      <p class="panel-muted">{{ record === null ? copy.absent + ' ' : '' }}{{ copy.hint }}</p>
      <div>
        <UiSelect v-model="target" :label="copy.select" :options="options" :disabled="busy" :dir="locale === 'fa' ? 'rtl' : 'ltr'" />
        <UiButton type="submit" :busy="busy" :disabled="record?.backend === target">{{ copy.save }}</UiButton>
      </div>
      <small v-if="saved" role="status">{{ copy.saved }}</small>
    </form>
  </section>
</template>

<style scoped>
.destination-form { display: grid; gap: .55rem; padding: .8rem; }
.destination-form div { display: flex; gap: .4rem; flex-wrap: wrap; align-items: center; }
</style>
