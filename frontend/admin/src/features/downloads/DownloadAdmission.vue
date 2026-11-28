<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, shallowRef, useTemplateRef } from 'vue'
import { PhDownloadSimple, PhX } from '@phosphor-icons/vue'
import type { Locale } from '../../shared/preferences'
import UiButton from '../../shared/ui/UiButton.vue'
import UiSelect from '../../shared/ui/UiSelect.vue'
import CopyValue from '../../shared/ui/CopyValue.vue'
import UiTextField from '../../shared/ui/UiTextField.vue'
import { admissionCopy } from './admission-copy'
import { downloadFormats, type DownloadSubmission, type DownloadsGateway } from './api'
import { admissionIssue, describeSubmissions } from './submission'
import type { AdmissionIssue } from './submission'

const props = defineProps<{ profileId: number; profileName: string; locale: Locale; gateway: DownloadsGateway }>()
const emit = defineEmits<{ close: []; refresh: [] }>()
const copy = computed(() => admissionCopy[props.locale])
const numbers = computed(() => new Intl.NumberFormat(props.locale, { useGrouping: false }))
const linkInput = useTemplateRef('linkInput')
const mode = ref<'link' | 'text'>('link')
const link = ref('')
const text = ref('')
const format = ref('saved')
const formatOptions = computed(() => [
  { value: 'saved', label: copy.value.savedFormat },
  ...downloadFormats.map(value => ({ value, label: formatLabel(value) })),
])
const busy = ref(false)
const issue = ref<AdmissionIssue>()
const rows = shallowRef<ReturnType<typeof describeSubmissions>>()
const accepted = computed(() => rows.value?.filter(row => row.id !== null).length ?? 0)
const issueText = computed(() => {
  const failure = issue.value
  if (!failure) return undefined
  if (failure.kind === 'invalid') return reason(failure.code)
  return copy.value[failure.kind]
})
const request = new AbortController()

function formatLabel(value: typeof downloadFormats[number]) {
  if (value === 'original' || value === 'audio') return copy.value[value]
  const quality = numbers.value.format(Number(value.slice(1)))
  return value.startsWith('v') ? copy.value.videoQuality(quality) : copy.value.audioQuality(quality)
}

function reason(code?: string) {
  const messages = copy.value
  return code && Object.hasOwn(messages.reasons, code) ? messages.reasons[code] : messages.invalid
}

function clearFeedback() {
  issue.value = undefined
  rows.value = undefined
}

async function submit() {
  const single = mode.value === 'link'
  const input = single ? link.value.trim() : text.value
  if (busy.value || !input.trim()) return
  clearFeedback()
  busy.value = true
  try {
    const selected = downloadFormats.find(value => value === format.value)
    const submitted: DownloadSubmission[] = single
      ? [{ offset: 0, id: await props.gateway.submitLink(props.profileId, input, request.signal, selected), error: null }]
      : await props.gateway.submitText(props.profileId, input, request.signal, selected)
    if (!request.signal.aborted) {
      rows.value = describeSubmissions(input, submitted)
      if (accepted.value) {
        if (single) link.value = ''
        else text.value = ''
        emit('refresh')
      }
    }
  } catch (error) {
    if (!request.signal.aborted) {
      const result = admissionIssue(error, single ? 'url' : 'text')
      issue.value = result
      if (result.kind === 'unconfirmed') emit('refresh')
    }
  } finally {
    busy.value = false
  }
}

onMounted(() => linkInput.value?.focus())
onBeforeUnmount(() => request.abort())
</script>

<template>
  <section id="download-admission" class="panel-card admission motion-enter" aria-labelledby="admission-title">
    <header class="panel-card-header">
      <div><h2 id="admission-title">{{ copy.open }}</h2><p class="panel-muted">{{ copy.description }} <strong><bdi>{{ profileName }}</bdi></strong></p></div>
      <button class="control icon-control secondary" type="button" :disabled="busy" :aria-label="copy.close" @click="emit('close')">
        <PhX :size="16" aria-hidden="true" />
      </button>
    </header>
    <form class="admission-form" :aria-busy="busy" @submit.prevent="submit">
      <fieldset class="admission-mode" :aria-label="copy.mode" :disabled="busy" @change="clearFeedback">
        <label><input v-model="mode" type="radio" name="admission-mode" value="link" /><span>{{ copy.link }}</span></label>
        <label><input v-model="mode" type="radio" name="admission-mode" value="text" /><span>{{ copy.text }}</span></label>
      </fieldset>
      <div class="admission-controls">
        <UiTextField v-if="mode === 'link'" id="admission-link" ref="linkInput" v-model="link"
          :label="copy.url" type="text" autocomplete="off" direction="ltr" :disabled="busy"
          :error="issue?.kind === 'invalid' ? issueText : undefined" @update:model-value="clearFeedback" />
        <div v-else class="field">
          <label for="admission-text">{{ copy.paste }}</label>
          <div class="control field-control textarea-control" :data-invalid="issue?.kind === 'invalid'">
            <textarea id="admission-text" v-model="text" rows="3" dir="auto" required :disabled="busy"
              spellcheck="false" :aria-invalid="issue?.kind === 'invalid'"
              :aria-describedby="issue?.kind === 'invalid' ? 'admission-hint admission-issue' : 'admission-hint'"
              @input="clearFeedback" />
          </div>
          <p id="admission-hint" class="field-hint">{{ copy.hint }}</p>
        </div>
        <UiSelect v-model="format" :label="copy.format" :options="formatOptions" :disabled="busy"
          :dir="locale === 'fa' ? 'rtl' : 'ltr'" @update:model-value="clearFeedback" />
        <UiButton type="submit" :busy="busy" :disabled="!(mode === 'link' ? link : text).trim()">
          <template #icon><PhDownloadSimple :size="15" aria-hidden="true" /></template>{{ copy.submit }}
        </UiButton>
      </div>
      <p v-if="issueText" id="admission-issue" role="alert"
        :class="[issue?.kind === 'invalid' ? 'field-error' : 'panel-alert', { 'accessible-error': mode === 'link' && issue?.kind === 'invalid' }]">{{ issueText }}</p>
    </form>
    <template v-if="rows !== undefined">
      <p v-if="!rows.length" class="admission-feedback panel-muted" role="status">{{ copy.noLinks }}</p>
      <template v-else>
        <div class="admission-feedback">
          <h3 id="admission-results">{{ copy.results }}</h3>
          <p role="status" class="panel-muted">{{ copy.summary(numbers.format(accepted), numbers.format(rows.length - accepted)) }}</p>
        </div>
        <div class="panel-table-scroll">
          <table class="panel-table admission-results" aria-labelledby="admission-results">
            <thead><tr><th scope="col">{{ copy.source }}</th><th scope="col">{{ copy.outcome }}</th><th scope="col">{{ copy.request }}</th></tr></thead>
            <tbody>
              <tr v-for="row in rows" :key="row.offset">
                <td>
                  <bdi dir="ltr" class="admission-excerpt">{{ row.excerpt }}</bdi>
                  <small v-if="mode === 'text'" class="panel-muted">{{ copy.position(numbers.format(row.line), numbers.format(row.column)) }}</small>
                </td>
                <td>
                  <span class="panel-pill" :data-tone="row.id === null ? 'error' : 'working'">{{ row.id === null ? copy.rejected : copy.accepted }}</span>
                  <small v-if="row.error" class="field-error">{{ reason(row.error) }}</small>
                </td>
                <td><CopyValue v-if="row.id !== null" :value="row.id" :label="locale === 'fa' ? 'کپی شناسهٔ درخواست' : 'Copy job ID'" :locale="locale" /><span v-else>—</span></td>
              </tr>
            </tbody>
          </table>
        </div>
      </template>
    </template>
  </section>
</template>

<style scoped>
.admission { margin-block-end: .65rem; }
.admission-form { display: grid; gap: .5rem; padding: .65rem .8rem; }
.admission-mode { display: flex; gap: .6rem; min-inline-size: 0; padding: 0; border: 0; }
.admission-mode label { display: flex; align-items: center; gap: .26rem; color: var(--muted); font-size: .78rem; cursor: pointer; }
.admission-mode label:has(:checked) { color: var(--ink); }
.admission-mode input { margin: 0; accent-color: var(--accent); }
.admission-controls { display: grid; grid-template-columns: minmax(0, 1fr) auto auto; gap: .52rem; align-items: end; }
.admission-controls .textarea-control textarea { min-block-size: 3.8rem; padding-block: .4rem; font-size: .86rem; }
.admission-controls:has(textarea) :is(.select-trigger, .ui-button) { align-self: center; }
.admission .icon-control { color: var(--muted); }
.admission-feedback { padding: .5rem .8rem; border-block-start: 1px solid var(--line); }
.admission-feedback h3 { font-size: .83rem; }
.admission-results { table-layout: fixed; min-inline-size: 26rem; }
.admission-results th:first-child { inline-size: 47%; }
.admission-results th:last-child { inline-size: 23%; }
.admission-results small, .admission-excerpt { display: block; }
.admission-excerpt { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.accessible-error { position: absolute; inline-size: 1px; block-size: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
@media (max-width: 460px) {
  .admission-controls { grid-template-columns: minmax(0, 1fr); }
  .admission-controls .ui-button { justify-self: start; }
  .admission-results { min-inline-size: 0; font-size: .76rem; }
  .admission-results :is(th, td) { padding-inline: .38rem; }
  .admission-results th:first-child { inline-size: 40%; }
  .admission-results th:last-child { inline-size: 27%; }
  .admission-excerpt {
    display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2;
    overflow-wrap: anywhere; white-space: normal;
  }
}
</style>
