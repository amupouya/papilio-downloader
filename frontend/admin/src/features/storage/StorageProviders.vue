<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref, shallowRef } from 'vue'
import { PhCloud, PhPlus } from '@phosphor-icons/vue'
import { AdminHttpError } from '../../shared/http/admin'
import { pageChoices } from '../../shared/http/pages'
import { asciiDigits } from '../../shared/locale/digits'
import PanelPagination from '../../shared/panel/PanelPagination.vue'
import { usePanelPage } from '../../shared/panel/page-resource'
import type { Locale } from '../../shared/preferences'
import CopyValue from '../../shared/ui/CopyValue.vue'
import UiButton from '../../shared/ui/UiButton.vue'
import UiSelect from '../../shared/ui/UiSelect.vue'
import UiTextField from '../../shared/ui/UiTextField.vue'
import ProviderConfig from './ProviderConfig.vue'
import { providerCopy } from './provider-copy'
import type { ProvidersGateway, StorageProvider } from './providers'

const props = defineProps<{ locale: Locale; gateway: ProvidersGateway }>()
const copy = computed(() => providerCopy[props.locale])
const filter = reactive({ title: '', active: 'all', ids: '', keys: '' })
const selected = ref({ title: '', active: 'all', ids: [] as string[], keys: [] as string[] })
const active = shallowRef<StorageProvider | null>()
const config = shallowRef<StorageProvider>()
const editor = shallowRef<StorageProvider | 'create'>()
const draft = reactive({ key: '', title: '', description: '' })
const action = shallowRef<{ kind: 'delete' | 'switch' | 'stop'; provider: StorageProvider }>()
const busy = ref(false)
const inspected = shallowRef<Map<number, boolean>>()
const notice = ref(false)
const failure = ref<'rejected' | 'uncertain'>()
const controller = new AbortController()

const { result, page, reading, issue, load } = usePanelPage(async (query: typeof selected.value, page: number, signal: AbortSignal) => {
  if (!query.keys.length && !query.ids.length) return props.gateway.list(query, page, signal)
  const rows = query.ids.length ? await props.gateway.providersByIds(query.ids, signal) : await props.gateway.providersByKeys(query.keys, signal)
  return { rows, total: rows.length, pages: 1, previous: false, next: false }
})

const options = computed(() => [
  { value: 'all', label: copy.value.all },
  ...pageChoices(result.value, 'is_active').map(option => ({
    value: String(option.id),
    label: option.id === true ? copy.value.enabled : copy.value.disabled,
  })),
])

function search() {
  const ids = asciiDigits(filter.ids).split(/[,،\s]+/).filter(Boolean)
  const keys = filter.keys.split(/[,،\s]+/).filter(Boolean)
  if (ids.some(id => !/^[1-9][0-9]{0,18}$/.test(id)) || (keys.length && ids.length)) {
    failure.value = 'rejected'
    return
  }
  failure.value = undefined
  inspected.value = undefined
  selected.value = { title: filter.title.trim(), active: filter.active, ids, keys }
  void load(selected.value)
}

async function readActive() {
  try { active.value = await props.gateway.current(controller.signal) }
  catch { if (!controller.signal.aborted) active.value = undefined }
}

async function inspect() {
  const rows = result.value?.rows ?? []
  busy.value = true
  failure.value = undefined
  try {
    const configs = await props.gateway.configs(rows.map(row => row.id), controller.signal)
    inspected.value = new Map(configs.map(row => [row.id, row.keys]))
  } catch { if (!controller.signal.aborted) failure.value = 'uncertain' }
  finally { busy.value = false }
}

function edit(record: StorageProvider | 'create') {
  const values = record === 'create' ? { key: '', title: '', description: '' } : { key: record.key, title: record.title, description: record.description ?? '' }
  Object.assign(draft, values)
  editor.value = record
  config.value = undefined
  action.value = undefined
}
async function open(row: StorageProvider) {
  busy.value = true
  failure.value = undefined
  try { edit(await props.gateway.record(row.id, controller.signal)) }
  catch { if (!controller.signal.aborted) failure.value = 'uncertain' }
  finally { busy.value = false }
}
function changed() {
  notice.value = true
  failure.value = undefined
  editor.value = undefined
  action.value = undefined
  config.value = undefined
  inspected.value = undefined
  void load(selected.value)
  void readActive()
}
async function save() {
  const update = editor.value
  const operation = action.value
  busy.value = true
  failure.value = undefined
  notice.value = false
  try {
    if (operation?.kind === 'delete') await props.gateway.remove(operation.provider.id, controller.signal)
    else if (operation) await props.gateway.activate(operation.provider.id, operation.kind === 'switch', controller.signal)
    else if (update) {
      const payload = { key: draft.key.trim(), title: draft.title.trim(), description: draft.description.trim() || null }
      if (update === 'create') await props.gateway.create(payload, controller.signal)
      else await props.gateway.update(update.id, payload, controller.signal)
    }
    changed()
  } catch (error) {
    if (!controller.signal.aborted) failure.value = error instanceof AdminHttpError && error.status < 500 ? 'rejected' : 'uncertain'
  } finally { busy.value = false }
}
onMounted(() => { search(); void readActive() })
onBeforeUnmount(() => controller.abort())
</script>

<template>
  <section class="panel-card s3-panel" aria-labelledby="s3-list-title">
    <header class="panel-card-header">
      <div><h2 id="s3-list-title"><PhCloud :size="17" aria-hidden="true" /> {{ copy.title }}</h2>
        <span v-if="active !== undefined" class="panel-muted">{{ active ? copy.active : copy.none }} <bdi v-if="active">{{ active.title }}</bdi></span>
      </div>
      <UiButton v-if="result" variant="secondary" :disabled="busy" @click="edit('create')"><template #icon><PhPlus :size="14" /></template>{{ copy.create }}</UiButton>
    </header>
    <form class="panel-toolbar" @submit.prevent="search">
      <UiTextField id="provider-title-filter" v-model="filter.title" :label="copy.find" type="text" autocomplete="off" :required="false" />
      <UiTextField id="provider-keys-filter" v-model="filter.keys" :label="copy.keys" type="text" autocomplete="off" direction="ltr" :required="false" />
      <UiTextField id="provider-ids-filter" v-model="filter.ids" :label="copy.ids" type="text" autocomplete="off" direction="ltr" :required="false" />
      <UiSelect v-model="filter.active" :label="copy.state" :options="options" :dir="locale === 'fa' ? 'rtl' : 'ltr'" />
      <UiButton type="submit" :busy="reading">{{ copy.search }}</UiButton>
    </form>
    <p v-if="notice" class="panel-message" role="status">{{ copy.saved }}</p>
    <p v-if="failure" class="panel-alert" role="alert">{{ copy[failure] }}</p>
    <form v-if="editor" class="panel-toolbar s3-edit motion-enter" @submit.prevent="save">
      <UiTextField id="provider-key" v-model="draft.key" :label="copy.key" type="text" autocomplete="off" direction="ltr" :disabled="editor !== 'create'" />
      <UiTextField id="provider-title" v-model="draft.title" :label="copy.name" type="text" autocomplete="off" />
      <UiTextField id="provider-description" v-model="draft.description" :label="copy.description" type="text" autocomplete="off" :required="false" />
      <UiButton type="submit" :busy="busy">{{ copy.save }}</UiButton>
      <UiButton variant="secondary" :disabled="busy" @click="editor = undefined">{{ copy.cancel }}</UiButton>
    </form>
    <div v-if="action" class="panel-toolbar s3-confirm motion-enter">
      <p>{{ action.kind === 'delete' ? copy.removal : action.kind === 'switch' ? copy.switch : copy.stop }} <bdi>{{ action.provider.title }}</bdi></p>
      <UiButton :busy="busy" @click="save">{{ copy.confirm }}</UiButton>
      <UiButton variant="secondary" :disabled="busy" @click="action = undefined">{{ copy.cancel }}</UiButton>
    </div>
    <p v-if="reading" class="panel-message" role="status">{{ copy.loading }}</p>
    <p v-else-if="issue" class="panel-alert" role="alert">{{ copy[issue] }}</p>
    <p v-else-if="!result?.rows.length" class="panel-message">{{ copy.noRows }}</p>
    <template v-else>
      <div class="panel-table-scroll">
        <table class="panel-table">
          <thead><tr><th scope="col">{{ copy.name }}</th><th scope="col">{{ copy.state }}</th><th scope="col">{{ copy.config }}</th></tr></thead>
          <tbody><tr v-for="row in result.rows" :key="row.id">
            <td><strong><bdi>{{ row.title }}</bdi></strong><small><bdi>{{ row.key }}</bdi></small><CopyValue :locale="locale" :value="row.id" :label="copy.copy" /></td>
            <td><span class="panel-pill" :data-tone="row.active ? 'working' : undefined">{{ row.active ? copy.enabled : copy.disabled }}</span>
              <small v-if="inspected">{{ inspected.get(row.id) ? copy.ready : copy.unconfigured }}</small>
            </td>
            <td><div class="s3-actions">
              <UiButton variant="secondary" :disabled="busy" @click="open(row)">{{ copy.edit }}</UiButton>
              <UiButton variant="secondary" :disabled="busy" @click="editor = undefined; action = undefined; config = row">{{ copy.config }}</UiButton>
              <UiButton variant="secondary" :disabled="busy" @click="editor = undefined; config = undefined; action = { kind: row.active ? 'stop' : 'switch', provider: row }">{{ row.active ? copy.deactivate : copy.activate }}</UiButton>
              <UiButton variant="secondary" :disabled="busy" @click="editor = undefined; config = undefined; action = { kind: 'delete', provider: row }">{{ copy.delete }}</UiButton>
            </div></td>
          </tr></tbody>
        </table>
      </div>
      <div class="s3-extra"><UiButton variant="secondary" :busy="busy" @click="inspect">{{ copy.inspect }}</UiButton></div>
    </template>
    <PanelPagination v-if="result" :locale="locale" :page="page" :pages="result.pages" :previous="result.previous" :next="result.next" @change="inspected = undefined; load(selected, $event)" />
  </section>
  <ProviderConfig v-if="config" :key="config.id" :locale="locale" :record="config" :gateway="gateway" @close="config = undefined" @saved="changed" />
</template>

<style scoped>
.s3-panel .panel-toolbar, .s3-extra { margin: 0; padding: .65rem .8rem; }
.s3-panel .panel-toolbar > .field { inline-size: min(100%, 11rem); }
.s3-edit, .s3-confirm { border-block-start: 1px solid var(--line); background: var(--field); }
.s3-confirm { background: var(--danger-soft); align-items: center; font-size: .8rem; }
.s3-actions { display: flex; flex-wrap: wrap; gap: .3rem; }
</style>
