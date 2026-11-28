<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref, shallowRef } from 'vue'
import { PhPlus } from '@phosphor-icons/vue'
import { AdminHttpError } from '../../shared/http/admin'
import { isId } from '../../shared/http/pages'
import { asciiDigits } from '../../shared/locale/digits'
import PanelPagination from '../../shared/panel/PanelPagination.vue'
import { usePanelPage } from '../../shared/panel/page-resource'
import type { Locale } from '../../shared/preferences'
import CopyValue from '../../shared/ui/CopyValue.vue'
import UiButton from '../../shared/ui/UiButton.vue'
import UiTextField from '../../shared/ui/UiTextField.vue'
import type { AccessGateway, Operator, OperatorInput } from './api'
import { accessCopy } from './locales'

const props = defineProps<{ locale: Locale; gateway: AccessGateway }>()
const copy = computed(() => accessCopy[props.locale])
const { result, page, issue, reading, load } = usePanelPage(props.gateway.operators)
const q = ref('')
const selected = ref('')
const operation = shallowRef<{ kind: 'create' } | { kind: 'edit' | 'role' | 'remove'; account: Operator }>()
const draft = reactive({ first: '', last: '', mobile: '', email: '', password: '', role: '', active: true })
const busy = ref(false)
const message = ref<'saved' | 'removed'>()
const formIssue = ref<'rejected' | 'uncertain'>()
const controller = new AbortController()

function show(kind: 'edit' | 'role' | 'remove', account: Operator) {
  Object.assign(draft, { ...account, email: account.email ?? '', role: String(account.roleId), password: '' })
  formIssue.value = undefined
  operation.value = { kind, account }
}
function create() {
  Object.assign(draft, { first: '', last: '', mobile: '', email: '', password: '', role: '', active: true })
  formIssue.value = undefined
  operation.value = { kind: 'create' }
}
async function open(account: Operator) {
  busy.value = true
  formIssue.value = undefined
  try { show('edit', await props.gateway.operator(account.id, controller.signal)) }
  catch { if (!controller.signal.aborted) formIssue.value = 'uncertain' }
  finally { busy.value = false }
}
function search() {
  selected.value = q.value.trim()
  void load(selected.value)
}
async function save() {
  const active = operation.value
  if (!active) return
  const roleId = Number(asciiDigits(draft.role).trim())
  if ((active.kind === 'create' || active.kind === 'role') && !isId(roleId)) {
    formIssue.value = 'rejected'
    return
  }
  busy.value = true
  formIssue.value = undefined
  message.value = undefined
  const input: OperatorInput = {
    first_name: draft.first.trim(), last_name: draft.last.trim(), mobile: asciiDigits(draft.mobile.trim()),
    email: draft.email.trim() || null, is_active: draft.active,
  }
  try {
    if (active.kind === 'create') await props.gateway.createOperator({ ...input, role_id: roleId, password: draft.password || null }, controller.signal)
    else if (active.kind === 'edit') await props.gateway.updateOperator(active.account.id, input, controller.signal)
    else if (active.kind === 'role') await props.gateway.setRole(active.account.id, roleId, controller.signal)
    else await props.gateway.removeOperator(active.account.id, controller.signal)
    message.value = active.kind === 'remove' ? 'removed' : 'saved'
    operation.value = undefined
    await load(selected.value)
  } catch (error) {
    if (!controller.signal.aborted) formIssue.value = error instanceof AdminHttpError && error.status < 500 ? 'rejected' : 'uncertain'
  } finally {
    draft.password = ''
    busy.value = false
  }
}
onMounted(search)
onBeforeUnmount(() => controller.abort())
</script>

<template>
  <section class="panel-card" :aria-label="copy.operators">
    <header class="panel-card-header"><h2>{{ copy.operators }}</h2>
      <UiButton v-if="result" variant="secondary" :disabled="busy" @click="create"><template #icon><PhPlus :size="14" /></template>{{ copy.operatorNew }}</UiButton>
    </header>
    <form class="panel-toolbar access-form" @submit.prevent="search">
      <UiTextField id="operator-search" v-model="q" :label="copy.search" type="text" autocomplete="off" :required="false" />
      <UiButton type="submit" :busy="reading">{{ copy.search }}</UiButton>
    </form>
    <p v-if="formIssue" class="panel-alert" role="alert">{{ copy[formIssue] }}</p>
    <p v-if="message" class="panel-message" role="status">{{ copy[message] }}</p>
    <form v-if="operation && operation.kind !== 'remove'" class="panel-toolbar access-form access-edit motion-enter" @submit.prevent="save">
      <template v-if="operation.kind !== 'role'">
        <UiTextField id="operator-first" v-model="draft.first" :label="copy.first" type="text" autocomplete="off" />
        <UiTextField id="operator-last" v-model="draft.last" :label="copy.last" type="text" autocomplete="off" />
        <UiTextField id="operator-mobile" v-model="draft.mobile" :label="copy.mobile" type="tel" inputmode="tel" autocomplete="off" direction="ltr" :digit-locale="locale" />
        <UiTextField id="operator-email" v-model="draft.email" :label="copy.email" type="text" autocomplete="off" :required="false" direction="ltr" />
        <label class="access-check"><input v-model="draft.active" type="checkbox" /> {{ copy.active }}</label>
      </template>
      <UiTextField v-if="operation.kind !== 'edit'" id="operator-role" v-model="draft.role" :label="copy.roleId" type="text" autocomplete="off" inputmode="numeric" direction="ltr" />
      <UiTextField v-if="operation.kind === 'create'" id="operator-password" v-model="draft.password" :label="copy.password" type="password" autocomplete="new-password" :required="false" />
      <UiButton type="submit" :busy="busy">{{ copy.save }}</UiButton>
      <UiButton variant="secondary" :disabled="busy" @click="operation = undefined; draft.password = ''">{{ copy.dismiss }}</UiButton>
    </form>
    <div v-if="operation?.kind === 'remove'" class="panel-toolbar access-form access-confirm motion-enter">
      <p>{{ copy.confirmHint }} <bdi>{{ operation.account.first }} {{ operation.account.last }}</bdi></p>
      <UiButton :busy="busy" @click="save">{{ copy.confirm }}</UiButton>
      <UiButton variant="secondary" :disabled="busy" @click="operation = undefined">{{ copy.dismiss }}</UiButton>
    </div>
    <p v-if="reading" class="panel-message" role="status">{{ copy.loading }}</p>
    <p v-else-if="issue" class="panel-alert" role="alert">{{ copy[issue] }}</p>
    <p v-else-if="!result?.rows.length" class="panel-message">{{ copy.empty }}</p>
    <div v-else class="panel-table-scroll">
      <table class="panel-table">
        <thead><tr><th scope="col">{{ copy.name }}</th><th scope="col" class="panel-wide">{{ copy.roleId }}</th><th scope="col">{{ copy.status }}</th><th scope="col">{{ copy.actions }}</th></tr></thead>
        <tbody><tr v-for="account in result.rows" :key="account.id">
          <td><strong><bdi>{{ account.first }} {{ account.last }}</bdi></strong>
            <small><bdi dir="ltr">{{ account.mobile }}</bdi></small><CopyValue :locale="locale" :value="account.id" :label="copy.id" />
          </td>
          <td class="panel-wide"><CopyValue :locale="locale" :value="account.roleId" :label="copy.id" /></td>
          <td><span class="panel-pill" :data-tone="account.active ? 'working' : undefined">{{ account.active ? copy.active : copy.inactive }}</span>
            <small v-if="account.owner">{{ copy.owner }}</small>
          </td>
          <td><div v-if="!account.owner" class="access-actions">
            <UiButton variant="secondary" :disabled="busy" @click="open(account)">{{ copy.edit }}</UiButton>
            <UiButton variant="secondary" :disabled="busy" @click="show('role', account)">{{ copy.assignRole }}</UiButton>
            <UiButton variant="secondary" :disabled="busy" @click="show('remove', account)">{{ copy.delete }}</UiButton>
          </div></td>
        </tr></tbody>
      </table>
    </div>
    <PanelPagination v-if="result" :locale="locale" :page="page" :pages="result.pages" :previous="result.previous" :next="result.next" @change="load(selected, $event)" />
  </section>
</template>
