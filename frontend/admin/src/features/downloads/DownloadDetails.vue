<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, shallowRef, useTemplateRef } from 'vue'
import { PhArrowsClockwise, PhX } from '@phosphor-icons/vue'
import { AdminHttpError } from '../../shared/http/admin'
import { readIssue } from '../../shared/http/pages'
import { formatBytes } from '../../shared/panel/format'
import type { Locale } from '../../shared/preferences'
import UiButton from '../../shared/ui/UiButton.vue'
import CopyValue from '../../shared/ui/CopyValue.vue'
import type { DownloadsGateway, JobDetails } from './api'
import type { DownloadCopy } from './locales'
import JobActions from './JobActions.vue'

const props = defineProps<{ profileId: number; id: number; locale: Locale; copy: DownloadCopy; gateway: DownloadsGateway }>()
const emit = defineEmits<{ close: []; changed: [] }>()
const heading = useTemplateRef('heading')
const number = computed(() => new Intl.NumberFormat(props.locale, { useGrouping: false }))
const date = computed(() => new Intl.DateTimeFormat(props.locale, { timeStyle: 'medium', dateStyle: 'medium' }))
const job = shallowRef<JobDetails>()
const issue = ref<'forbidden' | 'unavailable' | 'cannotCancel' | 'unconfirmed'>()
const reading = ref(false)
const writing = ref(false)
const confirm = ref(false)
const cancelled = ref(false)
const controller = new AbortController()

async function load() {
  if (reading.value || writing.value) return
  issue.value = undefined
  confirm.value = false
  reading.value = true
  try {
    job.value = await props.gateway.details(props.profileId, props.id, controller.signal)
  } catch (error) {
    if (!controller.signal.aborted) {
      issue.value = readIssue(error)
      if (issue.value === 'forbidden') job.value = undefined
    }
  } finally {
    reading.value = false
  }
}

async function cancel() {
  writing.value = true
  issue.value = undefined
  try {
    await props.gateway.cancel(props.profileId, props.id)
    cancelled.value = true
  } catch (error) {
    const status = error instanceof AdminHttpError ? error.status : undefined
    issue.value = status === 409 ? 'cannotCancel' : status === 403 ? 'forbidden' : 'unconfirmed'
  } finally {
    writing.value = false
    confirm.value = false
  }
  if (cancelled.value) {
    emit('changed')
    await load()
  }
}

onMounted(() => { heading.value?.focus(); void load() })
onBeforeUnmount(() => controller.abort())
</script>

<template>
  <section class="panel-card job-detail motion-enter" aria-labelledby="job-detail-title">
    <header class="panel-card-header">
      <h2 id="job-detail-title" ref="heading" tabindex="-1">{{ copy.detailTitle(number.format(id)) }}</h2>
      <div class="job-actions">
        <UiButton variant="secondary" :busy="reading" :disabled="writing" @click="load">
          <template #icon><PhArrowsClockwise :size="14" aria-hidden="true" /></template>{{ copy.refresh }}
        </UiButton>
        <button type="button" class="control icon-control" :aria-label="copy.close" :disabled="writing" @click="emit('close')">
          <PhX :size="15" aria-hidden="true" />
        </button>
      </div>
    </header>
    <div class="job-detail-content">
      <p v-if="cancelled" class="panel-muted" role="status">{{ copy.cancelled }}</p>
      <p v-if="issue" class="panel-alert" role="alert">{{ copy[issue] }}</p>
      <p v-if="reading && !job" class="panel-muted" role="status">{{ copy.loading }}</p>
      <template v-if="job">
        <p class="panel-pill">{{ copy.statusLabels[job.status] }}</p>
        <dl v-if="job.progress" class="job-metrics">
          <div><dt>{{ copy.received }}</dt><dd>{{ formatBytes(job.progress.received, locale) }}</dd></div>
          <div><dt>{{ copy.uploaded }}</dt><dd>{{ formatBytes(job.progress.uploaded, locale) }}</dd></div>
          <div v-if="job.completeIn !== null"><dt>{{ copy.completeIn }}</dt><dd>{{ copy.seconds(number.format(job.completeIn)) }}</dd></div>
        </dl>
        <progress v-if="job.progress?.total" :value="Math.min(job.progress.received, job.progress.total)" :max="job.progress.total" :aria-label="copy.received"></progress>
        <p v-if="job.progress" class="panel-muted">{{ copy.observedAt }} <time :datetime="job.progress.observedAt">{{ date.format(new Date(job.progress.observedAt)) }}</time></p>
        <p v-else class="panel-muted">{{ copy.noProgress }}</p>
        <p v-if="job.failure" class="panel-muted">{{ copy.failure }} <bdi>{{ job.failure }}</bdi></p>
        <h3>{{ copy.files }}</h3>
        <ul v-if="job.items.length" class="job-files">
          <li v-for="item in job.items" :key="item.position">
            <span>{{ copy.file }} {{ number.format(item.position + 1) }}</span>
            <div v-if="item.fileId" class="job-actions"><CopyValue :value="item.fileId" :label="copy.copyFile" :locale="locale" />
              <a class="panel-link" :href="`#/storage/${item.fileId}`">{{ locale === 'fa' ? 'مشاهدهٔ فایل' : 'Open file' }}</a>
            </div>
            <bdi v-else>{{ item.reason ?? '—' }}</bdi>
          </li>
        </ul>
        <p v-else class="panel-muted">{{ copy.noFiles }}</p>
        <JobActions v-if="!issue" :gateway="gateway" :profile-id="profileId" :job-id="id" :ready="job.status === 'ready' && !cancelled"
          :locale="locale" @forwarded="emit('changed')" />
        <div v-if="job.status === 'ready' && !issue && !cancelled">
          <template v-if="confirm">
            <p class="panel-muted">{{ copy.confirmNote }}</p>
            <div class="job-actions">
              <UiButton variant="secondary" :disabled="writing" @click="confirm = false">{{ copy.keep }}</UiButton>
              <UiButton variant="secondary" :busy="writing" @click="cancel">{{ copy.confirmCancel }}</UiButton>
            </div>
          </template>
          <UiButton v-else variant="secondary" :disabled="reading" @click="confirm = true">{{ copy.cancel }}</UiButton>
        </div>
      </template>
    </div>
  </section>
</template>

<style scoped>
.job-detail { margin-block-end: .85rem; }
.job-detail-content { display: grid; gap: .58rem; padding: .8rem; }
.job-detail-content h3 { margin: 0; font-size: .85rem; }
.job-detail-content .panel-pill { justify-self: start; }
.job-actions { display: flex; flex-wrap: wrap; align-items: center; gap: .35rem; }
.job-metrics { display: grid; grid-template-columns: repeat(auto-fit, minmax(6.5rem, 1fr)); gap: .5rem; margin: 0; }
.job-metrics div { padding: .52rem; border-radius: 6px; background: var(--field); }
.job-metrics dt { font-size: .75rem; color: var(--muted); }
.job-metrics dd { margin: .2rem 0 0; font-size: .92rem; font-weight: 640; }
progress { inline-size: 100%; block-size: .5rem; accent-color: var(--accent); }
.job-files { padding: 0; margin: 0; list-style: none; }
.job-files li { display: flex; justify-content: space-between; flex-wrap: wrap; gap: .45rem; padding: .35rem .15rem; border-block-end: 1px solid var(--line); font-size: .82rem; }
</style>
