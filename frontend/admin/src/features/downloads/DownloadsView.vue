<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, useTemplateRef, watch } from 'vue'
import { PhArrowRight, PhMagnifyingGlass, PhPlus } from '@phosphor-icons/vue'
import { AdminHttpError } from '../../shared/http/admin'
import { isId, readIssue } from '../../shared/http/pages'
import { asciiDigits } from '../../shared/locale/digits'
import type { Locale } from '../../shared/preferences'
import UiButton from '../../shared/ui/UiButton.vue'
import CopyValue from '../../shared/ui/CopyValue.vue'
import UiSelect from '../../shared/ui/UiSelect.vue'
import UiTextField from '../../shared/ui/UiTextField.vue'
import PanelPagination from '../../shared/panel/PanelPagination.vue'
import { usePanelPage } from '../../shared/panel/page-resource'
import type { UsersGateway } from '../users/api'
import { pageChoices } from '../../shared/http/pages'
import { jobStatuses } from './api'
import type { DownloadsGateway } from './api'
import { admissionCopy } from './admission-copy'
import DownloadAdmission from './DownloadAdmission.vue'
import DownloadDetails from './DownloadDetails.vue'
import { downloadCopy } from './locales'

const props = defineProps<{ locale: Locale; gateway: DownloadsGateway; users: UsersGateway; profileId?: number }>()
const copy = computed(() => downloadCopy[props.locale])
const heading = useTemplateRef('heading')
const admissionTrigger = useTemplateRef('admissionTrigger')
const admissionOpen = ref(false)
const profileInput = ref(props.profileId === undefined ? '' : String(props.profileId))
const profile = ref<Awaited<ReturnType<UsersGateway['profile']>>>()
const profileIssue = ref<'missingProfile' | 'forbidden' | 'unavailable'>()
const validating = ref(false)
const invalidProfile = ref(false)
const filter = ref('all')
const jobLookup = ref('')
const jobIds = ref<string[]>([])
const invalidJob = ref(false)
const chosenJob = ref<number>()
let detailTrigger: HTMLElement | undefined
const { result, page, reading, issue, load } = usePanelPage(props.gateway.list)
const controller = new AbortController()
const filters = computed(() => [
  { value: 'all', label: copy.value.all },
  ...pageChoices(result.value, 'status').map(option => {
    const status = jobStatuses.find(value => value === option.id)
    return { value: String(option.id), label: status ? copy.value.statusLabels[status] : option.label }
  }),
])

function selectProfile() {
  const value = asciiDigits(profileInput.value.trim())
  const selected = Number(value)
  invalidProfile.value = !/^\d+$/.test(value) || !isId(selected)
  if (!invalidProfile.value) {
    if (props.profileId === selected) void openProfile()
    else window.location.hash = '/downloads/' + selected
  }
}

function loadJobs(target = 1) {
  if (profile.value) {
    const status = jobStatuses.find(value => value === filter.value)
    void load({ profileId: profile.value.id, status, ids: jobIds.value }, target)
  }
}

function findJobs() {
  const ids = asciiDigits(jobLookup.value).split(/[,،\s]+/).filter(Boolean)
  invalidJob.value = ids.some(value => !/^[1-9][0-9]{0,18}$/.test(value))
  if (invalidJob.value) return
  jobIds.value = ids
  chosenJob.value = undefined
  loadJobs()
}

async function openProfile() {
  if (props.profileId === undefined || validating.value) return
  validating.value = true
  profileIssue.value = undefined
  profile.value = undefined
  try {
    const selected = await props.users.profile(props.profileId, controller.signal)
    if (!controller.signal.aborted) {
      profile.value = selected
      loadJobs()
    }
  } catch (error) {
    if (!controller.signal.aborted) {
      profileIssue.value = error instanceof AdminHttpError && error.status === 404 ? 'missingProfile' : readIssue(error)
    }
  } finally {
    validating.value = false
  }
}

async function closeAdmission() {
  admissionOpen.value = false
  await nextTick()
  admissionTrigger.value?.focus()
}

function refreshAfterAdmission() {
  if (filter.value === 'all') loadJobs()
  else filter.value = 'all'
}

function inspect(id: number, event: MouseEvent) {
  detailTrigger = event.currentTarget as HTMLElement
  chosenJob.value = id
}

function closeDetails() {
  chosenJob.value = undefined
  detailTrigger?.focus()
}

watch(filter, () => { chosenJob.value = undefined; loadJobs() })
onMounted(() => { heading.value?.focus(); void openProfile() })
onBeforeUnmount(() => controller.abort())
</script>

<template>
  <main class="panel-page motion-enter" aria-labelledby="downloads-title">
    <header class="panel-heading">
      <div><h1 id="downloads-title" ref="heading" tabindex="-1">{{ copy.title }}</h1><p>{{ copy.description }}</p></div>
      <a class="panel-link" href="#/users">{{ copy.users }}<PhArrowRight class="directional-icon" :size="14" aria-hidden="true" /></a>
    </header>
    <form class="panel-toolbar" @submit.prevent="selectProfile">
      <UiTextField id="download-profile" v-model="profileInput" type="text" inputmode="numeric" autocomplete="off"
        direction="ltr" :digit-locale="locale" :label="copy.profile" :error="invalidProfile ? copy.invalidProfile : undefined"
        @update:model-value="invalidProfile = false"
      >
        <template #icon><PhMagnifyingGlass :size="15" /></template>
      </UiTextField>
      <UiButton type="submit" :busy="validating">{{ copy.select }}</UiButton>
    </form>
    <p v-if="profileIssue" class="panel-alert" role="alert">{{ copy[profileIssue] }}</p>
    <p v-else-if="!profile && !validating" class="panel-message">{{ copy.chooseProfile }}</p>
    <template v-if="profile">
      <DownloadAdmission v-if="admissionOpen" :profile-id="profile.id" :profile-name="profile.name" :locale="locale" :gateway="gateway"
        @close="closeAdmission" @refresh="refreshAfterAdmission" />
      <DownloadDetails v-if="chosenJob !== undefined" :key="chosenJob" :profile-id="profile.id" :id="chosenJob"
        :locale="locale" :copy="copy" :gateway="gateway" @close="closeDetails" @changed="loadJobs(page)"
      />
      <section class="panel-card" :aria-busy="reading" aria-labelledby="jobs-list-title">
        <header class="panel-card-header">
          <div><h2 id="jobs-list-title">{{ copy.list }}</h2><p class="panel-muted">{{ copy.forProfile }} <bdi>{{ profile.name }}</bdi></p></div>
          <div class="queue-actions">
            <UiSelect v-model="filter" :label="copy.filter" :options="filters" :disabled="!!jobIds.length" :dir="locale === 'fa' ? 'rtl' : 'ltr'" />
            <UiButton ref="admissionTrigger" variant="secondary" :aria-expanded="admissionOpen"
              :aria-controls="admissionOpen ? 'download-admission' : undefined" @click="admissionOpen = true">
              <template #icon><PhPlus :size="15" aria-hidden="true" /></template>{{ admissionCopy[locale].open }}
            </UiButton>
          </div>
        </header>
        <form class="panel-toolbar queue-lookup" @submit.prevent="findJobs">
          <UiTextField id="download-job-search" v-model="jobLookup" type="text" autocomplete="off" :required="false" direction="ltr"
            :label="locale === 'fa' ? 'شناسه‌های درخواست' : 'Job IDs'" :error="invalidJob ? locale === 'fa' ? 'شناسه باید عدد مثبت باشد.' : 'Enter positive numeric IDs.' : undefined"
          />
          <UiButton type="submit" variant="secondary" :busy="reading">{{ locale === 'fa' ? 'جست‌وجوی شناسه' : 'Find by ID' }}</UiButton>
        </form>
        <p v-if="reading" class="panel-message" role="status">{{ copy.loading }}</p>
        <div v-else-if="issue" class="panel-message">
          <p class="panel-alert" role="alert">{{ copy[issue] }}</p>
          <UiButton v-if="issue === 'unavailable'" variant="secondary" @click="loadJobs(page)">{{ copy.retry }}</UiButton>
        </div>
        <p v-else-if="result && !result.rows.length" class="panel-message">{{ copy.empty }}</p>
        <div v-else-if="result" class="panel-table-scroll">
          <table class="panel-table" aria-labelledby="jobs-list-title">
            <thead><tr><th scope="col">{{ copy.id }}</th><th scope="col">{{ copy.status }}</th><th scope="col">{{ copy.actions }}</th></tr></thead>
            <tbody><tr v-for="job in result.rows" :key="job.id">
              <td><CopyValue :value="job.id" :label="copy.copyJob" :locale="locale" /></td>
              <td><span class="panel-pill" :data-tone="job.status === 'failed' ? 'error' : job.status === 'running' ? 'working' : undefined">{{ copy.statusLabels[job.status] }}</span></td>
              <td><UiButton variant="secondary" :aria-label="copy.detailsFor(job.id)" :aria-expanded="chosenJob === job.id" @click="inspect(job.id, $event)">{{ copy.details }}</UiButton></td>
            </tr></tbody>
          </table>
        </div>
        <PanelPagination v-if="result" :locale="locale" :page="page" :pages="result.pages"
          :previous="result.previous" :next="result.next" @change="loadJobs" />
      </section>
    </template>
  </main>
</template>

<style scoped>
.queue-actions { display: flex; flex-wrap: wrap; align-items: center; gap: .4rem; }
.queue-lookup { margin: 0; padding: .55rem .8rem; }
</style>
