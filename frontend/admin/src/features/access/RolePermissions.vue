<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, shallowRef } from 'vue'
import { AdminHttpError } from '../../shared/http/admin'
import { isId } from '../../shared/http/pages'
import { asciiDigits } from '../../shared/locale/digits'
import PanelPagination from '../../shared/panel/PanelPagination.vue'
import { usePanelPage } from '../../shared/panel/page-resource'
import type { Locale } from '../../shared/preferences'
import CopyValue from '../../shared/ui/CopyValue.vue'
import UiButton from '../../shared/ui/UiButton.vue'
import UiTextField from '../../shared/ui/UiTextField.vue'
import type { AccessGateway, Definition, PermissionAssignment } from './api'
import { accessCopy } from './locales'

const props = defineProps<{ locale: Locale; role: Definition; gateway: AccessGateway }>()
const emit = defineEmits<{ close: [] }>()
const copy = computed(() => accessCopy[props.locale])
const { result, page, issue, reading, load } = usePanelPage(props.gateway.assignments)
const permissions = { read: 1, create: 2, update: 4, remove: 8 } as const
type Permission = keyof typeof permissions
const bits = Object.keys(permissions) as Permission[]
const editing = shallowRef<'new' | 'bulkAdd' | 'bulkEdit' | PermissionAssignment>()
const removal = shallowRef<PermissionAssignment>()
const scope = ref('')
const checks = ref<Permission[]>([])
const busy = ref(false)
const message = ref<'saved' | 'removed'>()
const operatorIssue = ref<'rejected' | 'uncertain'>()
const rejected = ref<number[]>([])
const bulk = computed(() => editing.value === 'bulkAdd' || editing.value === 'bulkEdit')
const controller = new AbortController()

function labels(mask: number) { return bits.filter(bit => (mask & permissions[bit]) !== 0) }
function edit(row: 'new' | 'bulkAdd' | 'bulkEdit' | PermissionAssignment) {
  editing.value = row
  removal.value = undefined
  scope.value = typeof row === 'string' ? '' : String(row.scopeId)
  checks.value = typeof row === 'string' ? [] : labels(row.mask)
  operatorIssue.value = undefined
}
async function save() {
  const role = props.role.id
  const rawIds = asciiDigits(scope.value).split(/[,،\s]+/).filter(Boolean)
  const ids = [...new Set(rawIds.map(Number))]
  const id = ids[0]
  const target = removal.value
  if (!target && (!id || ids.length > 100 || (!bulk.value && ids.length !== 1)
    || ids.some(value => !isId(value)) || rawIds.some(value => !/^[1-9][0-9]*$/.test(value)))) {
    operatorIssue.value = 'rejected'
    return
  }
  operatorIssue.value = undefined
  message.value = undefined
  rejected.value = []
  busy.value = true
  try {
    if (target) {
      await props.gateway.removeAssignment(role, target.scopeId, controller.signal)
      message.value = 'removed'
    } else if (id) {
      const mask = checks.value.reduce((value, bit) => value | permissions[bit], 0)
      if (editing.value === 'new') await props.gateway.assign(role, id, mask, controller.signal)
      else if (bulk.value) {
        const saved = await props.gateway.saveAssignments(role, editing.value === 'bulkAdd' ? 'POST' : 'PATCH', ids, mask, controller.signal)
        const accepted = new Set(saved.map(row => row.scopeId))
        rejected.value = ids.filter(value => !accepted.has(value))
      }
      else await props.gateway.updateAssignment(role, id, mask, controller.signal)
      if (rejected.value.length < ids.length) message.value = 'saved'
    }
    editing.value = undefined
    removal.value = undefined
    await load(role)
  } catch (error) {
    if (!controller.signal.aborted) operatorIssue.value = error instanceof AdminHttpError && error.status < 500 ? 'rejected' : 'uncertain'
  } finally { busy.value = false }
}
onMounted(() => { void load(props.role.id) })
onBeforeUnmount(() => controller.abort())
</script>

<template>
  <section class="panel-card access-section motion-enter" aria-labelledby="role-permissions">
    <header class="panel-card-header"><h2 id="role-permissions">{{ copy.permissions }} · <bdi>{{ role.title }}</bdi></h2>
      <div class="access-actions">
        <UiButton v-if="result" variant="secondary" :disabled="busy" @click="edit('new')">{{ copy.assign }}</UiButton>
        <UiButton v-if="result" variant="secondary" :disabled="busy" @click="edit('bulkAdd')">{{ copy.bulkAdd }}</UiButton>
        <UiButton v-if="result" variant="secondary" :disabled="busy" @click="edit('bulkEdit')">{{ copy.bulkEdit }}</UiButton>
        <UiButton variant="secondary" :disabled="busy" @click="emit('close')">{{ copy.dismiss }}</UiButton>
      </div>
    </header>
    <p v-if="operatorIssue" class="panel-alert" role="alert">{{ copy[operatorIssue] }}</p>
    <p v-if="message" class="panel-message" role="status">{{ copy[message] }}</p>
    <p v-if="rejected.length" class="panel-alert" role="alert">{{ copy.skipped }} · <bdi>{{ rejected.join(', ') }}</bdi></p>
    <form v-if="editing" class="panel-toolbar access-form access-edit motion-enter" @submit.prevent="save">
      <UiTextField id="permission-scope" v-model="scope" :label="bulk ? copy.bulkIds : copy.scopeId" type="text"
        :inputmode="bulk ? undefined : 'numeric'" autocomplete="off" direction="ltr" :disabled="typeof editing !== 'string'" />
      <label v-for="bit in bits" :key="bit" class="access-check"><input v-model="checks" :value="bit" type="checkbox" /> {{ copy[bit] }}</label>
      <UiButton type="submit" :busy="busy">{{ copy.save }}</UiButton>
    </form>
    <div v-if="removal" class="panel-toolbar access-form access-confirm motion-enter">
      <p>{{ copy.removeHint }}</p>
      <UiButton :busy="busy" @click="save">{{ copy.confirm }}</UiButton>
      <UiButton variant="secondary" :disabled="busy" @click="removal = undefined">{{ copy.dismiss }}</UiButton>
    </div>
    <p v-if="reading" class="panel-message" role="status">{{ copy.loading }}</p>
    <p v-else-if="issue" class="panel-alert" role="alert">{{ copy[issue] }}</p>
    <p v-else-if="!result?.rows.length" class="panel-message">{{ copy.empty }}</p>
    <div v-else class="panel-table-scroll">
      <table class="panel-table">
        <thead><tr><th scope="col">{{ copy.scopeId }}</th><th scope="col">{{ copy.permissions }}</th><th scope="col">{{ copy.actions }}</th></tr></thead>
        <tbody><tr v-for="row in result.rows" :key="row.scopeId">
          <td><CopyValue :value="row.scopeId" :label="copy.id" :locale="locale" /></td>
          <td>
            <span v-for="bit in labels(row.mask)" :key="bit" class="panel-pill" data-tone="working">{{ copy[bit] }}</span>
            <small v-if="!row.mask">{{ copy.none }}</small>
          </td>
          <td><div class="access-actions">
            <UiButton variant="secondary" :disabled="busy" @click="edit(row)">{{ copy.editGrant }}</UiButton>
            <UiButton variant="secondary" :disabled="busy" @click="editing = undefined; removal = row">{{ copy.dismissAssignment }}</UiButton>
          </div></td>
        </tr></tbody>
      </table>
    </div>
    <PanelPagination v-if="result" :locale="locale" :page="page" :pages="result.pages" :previous="result.previous" :next="result.next" @change="load(role.id, $event)" />
  </section>
</template>
