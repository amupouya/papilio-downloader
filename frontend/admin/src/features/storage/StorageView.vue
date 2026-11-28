<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref, useTemplateRef } from 'vue'
import { PhArchive, PhCloud, PhMagnifyingGlass, PhUploadSimple } from '@phosphor-icons/vue'
import { AdminHttpError } from '../../shared/http/admin'
import { asciiDigits } from '../../shared/locale/digits'
import PanelPagination from '../../shared/panel/PanelPagination.vue'
import { usePanelPage } from '../../shared/panel/page-resource'
import type { Locale } from '../../shared/preferences'
import CopyValue from '../../shared/ui/CopyValue.vue'
import UiButton from '../../shared/ui/UiButton.vue'
import UiFileField from '../../shared/ui/UiFileField.vue'
import UiTextField from '../../shared/ui/UiTextField.vue'
import type { FileFilter, StorageGateway } from './api'
import FileTransfer from './FileTransfer.vue'
import StorageDestination from './StorageDestination.vue'
import StorageProviders from './StorageProviders.vue'

const props = defineProps<{ gateway: StorageGateway; locale: Locale; fileId?: number }>()
const copy = computed(() => props.locale === 'fa' ? {
  title: 'ذخیره‌سازی', intro: 'فایل‌های ثبت‌شده، دریافت محتوا و مقصد ذخیره‌سازی.',
  inventory: 'فایل‌ها', name: 'نام فایل', mime: 'نوع رسانه', content: 'شناسهٔ محتوا', ids: 'شناسهٔ فایل', idHint: 'یک یا چند شناسه، جداشده با ویرگول',
  search: 'جست‌وجو', file: 'انتخاب فایل', upload: 'آپلود فایل', uploaded: 'فایل ذخیره شد.',
  id: 'کپی شناسهٔ فایل', copyContent: 'کپی شناسهٔ محتوا', actions: 'عملیات', date: 'ثبت',
  loading: 'در حال دریافت…', empty: 'فایلی پیدا نشد.', forbidden: 'دسترسی ذخیره‌سازی را نداری.',
  unavailable: 'دریافت اطلاعات ذخیره‌سازی ممکن نشد.', rejected: 'فایل پذیرفته نشد. نوع و حجم آن را بررسی کن.', uploadFailed: 'ذخیرهٔ فایل تأیید نشد.',
  invalidIds: 'شناسه‌ها باید عدد مثبت باشند.',
  connections: 'اتصال‌های S3',
} : {
  title: 'Storage', intro: 'Stored files, content transfers and the storage destination.',
  inventory: 'Files', name: 'File name', mime: 'Media type', content: 'Content ID', ids: 'File ID', idHint: 'One or more comma-separated IDs',
  search: 'Search', file: 'Choose a file', upload: 'Upload file', uploaded: 'File stored.',
  id: 'Copy file ID', copyContent: 'Copy content ID', actions: 'Actions', date: 'Created',
  loading: 'Loading…', empty: 'No files found.', forbidden: 'You do not have access to storage.',
  unavailable: 'Could not load storage data.', rejected: 'The file was rejected. Check its type and size.', uploadFailed: 'The upload could not be confirmed.',
  invalidIds: 'Use positive numeric file IDs.',
  connections: 'S3 connections',
})
const heading = useTemplateRef('heading')
const tab = ref<'files' | 'connections'>('files')
const picked = ref<File>()
const uploading = ref(false)
const uploadIssue = ref<'forbidden' | 'rejected' | 'uploadFailed'>()
const uploaded = ref(false)
const ids = ref(props.fileId === undefined ? '' : String(props.fileId))
const invalidIds = ref(false)
const filters = reactive<FileFilter>({ name: '', mime: '', content: '' })
const selected = ref({ ...filters, ids: [] as string[] })
const dates = computed(() => new Intl.DateTimeFormat(props.locale, { dateStyle: 'medium', timeStyle: 'short' }))
const controller = new AbortController()

const { result, page, issue, reading, load } = usePanelPage(async (query: FileFilter & { ids: string[] }, page: number, signal: AbortSignal) => {
  if (!query.ids.length) return props.gateway.list(query, page, signal)
  const id = query.ids[0]
  try {
    const rows = id && query.ids.length === 1 ? [await props.gateway.byId(id, signal)] : await props.gateway.byIds(query.ids, signal)
    return { rows, total: rows.length, pages: 1, previous: false, next: false }
  } catch (error) {
    if (error instanceof AdminHttpError && error.status === 404) return { rows: [], total: 0, pages: 1, previous: false, next: false }
    throw error
  }
})

function search() {
  const fileIds = asciiDigits(ids.value).split(/[,،\s]+/).filter(Boolean)
  invalidIds.value = fileIds.some(id => !/^[1-9][0-9]{0,18}$/.test(id))
  if (invalidIds.value) return
  selected.value = {
    name: filters.name.trim(), mime: filters.mime.trim(), content: asciiDigits(filters.content.trim()),
    ids: fileIds,
  }
  void load(selected.value)
}

async function upload() {
  if (!picked.value) return
  uploading.value = true
  uploaded.value = false
  uploadIssue.value = undefined
  try {
    const record = await props.gateway.upload(picked.value, controller.signal)
    uploaded.value = true
    picked.value = undefined
    ids.value = String(record.id)
    search()
  } catch (error) {
    if (!controller.signal.aborted) {
      const status = error instanceof AdminHttpError ? error.status : undefined
      uploadIssue.value = status === 403 ? 'forbidden' : status === 413 || status === 422 || status === 409 ? 'rejected' : 'uploadFailed'
    }
  } finally { uploading.value = false }
}

onMounted(() => { heading.value?.focus(); search() })
onBeforeUnmount(() => controller.abort())
</script>

<template>
  <main class="panel-page motion-enter" aria-labelledby="storage-title">
    <header class="panel-heading"><div><h1 id="storage-title" ref="heading" tabindex="-1">{{ copy.title }}</h1><p>{{ copy.intro }}</p></div></header>
    <div class="storage-tabs" role="group" :aria-label="copy.title">
      <UiButton variant="secondary" :aria-pressed="tab === 'files'" @click="tab = 'files'"><template #icon><PhArchive :size="15" /></template>{{ copy.inventory }}</UiButton>
      <UiButton variant="secondary" :aria-pressed="tab === 'connections'" @click="tab = 'connections'"><template #icon><PhCloud :size="15" /></template>{{ copy.connections }}</UiButton>
    </div>
    <section v-if="tab === 'files'" class="panel-card storage-files" aria-labelledby="storage-files-title" :aria-busy="reading">
      <header class="panel-card-header"><h2 id="storage-files-title"><PhArchive :size="17" aria-hidden="true" /> {{ copy.inventory }}</h2></header>
      <form class="panel-toolbar storage-toolbar" @submit.prevent="search">
        <UiTextField id="file-name-filter" v-model="filters.name" :label="copy.name" type="text" autocomplete="off" :required="false" />
        <UiTextField id="file-mime-filter" v-model="filters.mime" :label="copy.mime" type="text" autocomplete="off" :required="false" direction="ltr" />
        <UiTextField id="file-content-filter" v-model="filters.content" :label="copy.content" type="text" inputmode="numeric" autocomplete="off" :required="false" direction="ltr" />
        <UiTextField id="file-id-filter" v-model="ids" :label="copy.ids" type="text" autocomplete="off" :required="false" direction="ltr" :title="copy.idHint" :error="invalidIds ? copy.invalidIds : undefined" />
        <UiButton type="submit" :busy="reading"><template #icon><PhMagnifyingGlass :size="14" /></template>{{ copy.search }}</UiButton>
      </form>
      <form class="storage-upload" @submit.prevent="upload">
        <UiFileField id="storage-file-input" v-model="picked" :locale="locale" :label="copy.file" :disabled="uploading" />
        <UiButton type="submit" variant="secondary" :busy="uploading" :disabled="!picked"><template #icon><PhUploadSimple :size="14" /></template>{{ copy.upload }}</UiButton>
      </form>
      <p v-if="uploadIssue" class="panel-alert" role="alert">{{ copy[uploadIssue] }}</p>
      <p v-if="uploaded" class="panel-message" role="status">{{ copy.uploaded }}</p>
      <p v-if="reading" class="panel-message" role="status">{{ copy.loading }}</p>
      <p v-else-if="issue" class="panel-alert" role="alert">{{ copy[issue] }}</p>
      <p v-else-if="!result?.rows.length" class="panel-message">{{ copy.empty }}</p>
      <div v-else class="panel-table-scroll">
        <table class="panel-table">
          <thead><tr><th scope="col">{{ copy.name }}</th><th scope="col" class="panel-wide">{{ copy.content }}</th><th scope="col" class="panel-wide">{{ copy.date }}</th><th scope="col">{{ copy.actions }}</th></tr></thead>
          <tbody>
            <tr v-for="file in result.rows" :key="file.id">
              <td><strong><bdi>{{ file.name }}</bdi></strong><small><bdi>{{ file.mime }}</bdi></small><CopyValue :value="file.id" :label="copy.id" :locale="locale" /></td>
              <td class="panel-wide"><CopyValue :value="file.contentId" :label="copy.copyContent" :locale="locale" /></td>
              <td class="panel-wide"><time :datetime="file.at">{{ dates.format(new Date(file.at)) }}</time></td>
              <td><FileTransfer :id="file.id" :name="file.name" :locale="locale" :gateway="gateway" /></td>
            </tr>
          </tbody>
        </table>
      </div>
      <PanelPagination v-if="result" :locale="locale" :page="page" :pages="result.pages" :previous="result.previous" :next="result.next" @change="load(selected, $event)" />
    </section>
    <StorageProviders v-else :locale="locale" :gateway="gateway.providers" />
    <div class="storage-destination"><StorageDestination :locale="locale" :gateway="gateway" /></div>
  </main>
</template>

<style scoped>
.storage-destination { margin-block-start: .7rem; }
.storage-tabs { display: flex; flex-wrap: wrap; gap: .35rem; margin-block-end: .65rem; }
.storage-tabs [aria-pressed='true'] { color: var(--accent); background: var(--accent-soft); }
.storage-toolbar, .storage-upload { display: flex; flex-wrap: wrap; align-items: end; gap: .5rem; padding: .65rem .8rem; }
.storage-toolbar { margin: 0; }
.storage-toolbar .field { inline-size: min(100%, 10.5rem); }
.storage-upload { border-block-start: 1px solid var(--line); }
.storage-upload .file-field { inline-size: min(100%, 15rem); }
</style>
