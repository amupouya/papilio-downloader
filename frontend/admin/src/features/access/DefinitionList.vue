<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { PhPlus } from '@phosphor-icons/vue'
import { AdminHttpError } from '../../shared/http/admin'
import PanelPagination from '../../shared/panel/PanelPagination.vue'
import { usePanelPage } from '../../shared/panel/page-resource'
import type { Locale } from '../../shared/preferences'
import CopyValue from '../../shared/ui/CopyValue.vue'
import UiButton from '../../shared/ui/UiButton.vue'
import UiSelect from '../../shared/ui/UiSelect.vue'
import UiTextField from '../../shared/ui/UiTextField.vue'
import type { Definition, DefinitionGateway, DefinitionInput } from './api'
import { accessCopy } from './locales'

const props = defineProps<{ locale: Locale; kind: 'roles' | 'scopes'; gateway: DefinitionGateway }>()
const emit = defineEmits<{ permissions: [role: Definition] }>()
const copy = computed(() => accessCopy[props.locale])
const { result, page, issue, reading, load } = usePanelPage(props.gateway.list)
const title = ref('')
const state = ref('all')
const filter = ref({ title: '', active: 'all' })
const options = computed(() => [{ value: 'all', label: copy.value.all }, { value: 'true', label: copy.value.active }, { value: 'false', label: copy.value.inactive }])
const editor = ref<'new' | Definition>()
const remove = ref<Definition>()
const draft = reactive({ key: '', title: '', description: '', active: true })
const busy = ref(false)
const message = ref<'saved' | 'removed'>()
const operationIssue = ref<'rejected' | 'uncertain'>()
const controller = new AbortController()

function search() {
  filter.value = { title: title.value.trim(), active: state.value }
  void load(filter.value)
}
function edit(record: 'new' | Definition) {
  editor.value = record
  remove.value = undefined
  operationIssue.value = undefined
  Object.assign(draft, record === 'new' ? { key: '', title: '', description: '', active: true }
    : { key: record.key, title: record.title, description: record.description ?? '', active: record.active })
}
async function open(record: Definition) {
  operationIssue.value = undefined
  busy.value = true
  try { edit(await props.gateway.get(record.id, controller.signal)) }
  catch { if (!controller.signal.aborted) operationIssue.value = 'uncertain' }
  finally { busy.value = false }
}
async function submit() {
  const record = editor.value
  const target = remove.value
  busy.value = true
  operationIssue.value = undefined
  message.value = undefined
  try {
    if (target) {
      await props.gateway.remove(target.id, controller.signal)
      message.value = 'removed'
    } else if (record) {
      const input: DefinitionInput = { key: draft.key.trim(), title: draft.title.trim(), description: draft.description.trim() || null, is_active: draft.active }
      if (record === 'new') await props.gateway.create(input, controller.signal)
      else await props.gateway.update(record.id, input, controller.signal)
      message.value = 'saved'
    }
    editor.value = undefined
    remove.value = undefined
    await load(filter.value)
  } catch (error) {
    if (!controller.signal.aborted) operationIssue.value = error instanceof AdminHttpError && error.status < 500 ? 'rejected' : 'uncertain'
  } finally { busy.value = false }
}
onMounted(search)
onBeforeUnmount(() => controller.abort())
</script>

<template>
  <section class="panel-card" :aria-label="copy[kind]">
    <header class="panel-card-header">
      <h2>{{ copy[kind] }}</h2>
      <UiButton v-if="result" variant="secondary" :disabled="busy" @click="edit('new')">
        <template #icon><PhPlus :size="14" /></template>{{ kind === 'roles' ? copy.newRole : copy.newScope }}
      </UiButton>
    </header>
    <form class="panel-toolbar access-form" @submit.prevent="search">
      <UiTextField id="access-title-filter" v-model="title" :label="copy.titleFilter" type="text" autocomplete="off" :required="false" />
      <UiSelect v-model="state" :label="copy.status" :options="options" :dir="locale === 'fa' ? 'rtl' : 'ltr'" />
      <UiButton type="submit" :busy="reading">{{ copy.search }}</UiButton>
    </form>
    <p v-if="operationIssue" class="panel-alert" role="alert">{{ copy[operationIssue] }}</p>
    <p v-if="message" class="panel-message" role="status">{{ copy[message] }}</p>
    <form v-if="editor" class="panel-toolbar access-form access-edit motion-enter" @submit.prevent="submit">
      <UiTextField id="access-key" v-model="draft.key" :label="copy.key" type="text" autocomplete="off" direction="ltr" :disabled="editor !== 'new'" />
      <UiTextField id="access-title" v-model="draft.title" :label="copy.label" type="text" autocomplete="off" />
      <UiTextField id="access-description" v-model="draft.description" :label="copy.description" type="text" autocomplete="off" :required="false" />
      <label class="access-check"><input v-model="draft.active" type="checkbox" /> {{ copy.active }}</label>
      <UiButton type="submit" :busy="busy">{{ copy.save }}</UiButton>
      <UiButton variant="secondary" :disabled="busy" @click="editor = undefined">{{ copy.dismiss }}</UiButton>
    </form>
    <div v-if="remove" class="panel-toolbar access-form access-confirm motion-enter">
      <p>{{ copy.confirmHint }} <bdi>{{ remove.title }}</bdi></p>
      <UiButton :busy="busy" @click="submit">{{ copy.confirm }}</UiButton>
      <UiButton variant="secondary" :disabled="busy" @click="remove = undefined">{{ copy.dismiss }}</UiButton>
    </div>
    <p v-if="reading" class="panel-message" role="status">{{ copy.loading }}</p>
    <p v-else-if="issue" class="panel-alert" role="alert">{{ copy[issue] }}</p>
    <p v-else-if="!result?.rows.length" class="panel-message">{{ copy.empty }}</p>
    <div v-else class="panel-table-scroll">
      <table class="panel-table">
        <thead><tr><th scope="col">{{ copy.label }}</th><th scope="col">{{ copy.status }}</th><th scope="col">{{ copy.actions }}</th></tr></thead>
        <tbody><tr v-for="record in result.rows" :key="record.id">
          <td><strong><bdi>{{ record.title }}</bdi></strong><small><bdi>{{ record.key }}</bdi></small><CopyValue :locale="locale" :value="record.id" :label="copy.id" /></td>
          <td><span class="panel-pill" :data-tone="record.active ? 'working' : undefined">{{ record.active ? copy.active : copy.inactive }}</span></td>
          <td><div class="access-actions">
            <UiButton variant="secondary" :disabled="busy" @click="open(record)">{{ copy.edit }}</UiButton>
            <UiButton v-if="kind === 'roles'" variant="secondary" :disabled="busy" @click="emit('permissions', record)">{{ copy.permissions }}</UiButton>
            <UiButton variant="secondary" :disabled="busy" @click="editor = undefined; remove = record">{{ copy.delete }}</UiButton>
          </div></td>
        </tr></tbody>
      </table>
    </div>
    <PanelPagination v-if="result" :locale="locale" :page="page" :pages="result.pages" :previous="result.previous" :next="result.next" @change="load(filter, $event)" />
  </section>
</template>
