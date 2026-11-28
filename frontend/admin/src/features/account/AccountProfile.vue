<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { PhLockKey, PhUserCircle } from '@phosphor-icons/vue'
import { AdminHttpError } from '../../shared/http/admin'
import type { Locale } from '../../shared/preferences'
import UiButton from '../../shared/ui/UiButton.vue'
import UiTextField from '../../shared/ui/UiTextField.vue'
import type { Account } from '../auth/api'
import type { AccountGateway } from './api'

const props = defineProps<{ locale: Locale; gateway: AccountGateway }>()
const emit = defineEmits<{ profile: [account: Account] }>()
const copy = computed(() => props.locale === 'fa' ? {
  profile: 'پروفایل', first: 'نام', last: 'نام خانوادگی', phone: 'شماره موبایل', save: 'ذخیرهٔ نام', saved: 'نام ذخیره شد.',
  password: 'رمز عبور', old: 'رمز فعلی', next: 'رمز جدید', change: 'تغییر رمز', changed: 'رمز عبور تغییر کرد.',
  failed: 'عملیات تأیید نشد.', rejected: 'اطلاعات واردشده پذیرفته نشد.', loading: 'در حال دریافت…',
} : {
  profile: 'Profile', first: 'First name', last: 'Last name', phone: 'Mobile', save: 'Save name', saved: 'Name saved.',
  password: 'Password', old: 'Current password', next: 'New password', change: 'Change password', changed: 'Password changed.',
  failed: 'The operation could not be confirmed.', rejected: 'The supplied details were rejected.', loading: 'Loading…',
})
const loading = ref(true)
const mobile = ref('')
const first = ref('')
const last = ref('')
const current = ref('')
const next = ref('')
const busy = ref<'profile' | 'password'>()
const message = ref<'saved' | 'changed'>()
const issue = ref<'rejected' | 'failed'>()
const controller = new AbortController()

function apply(account: Account) {
  mobile.value = account.mobile
  first.value = account.firstName
  last.value = account.lastName
}
function fail(error: unknown) {
  if (controller.signal.aborted) return
  const status = error instanceof AdminHttpError ? error.status : undefined
  issue.value = status === 401 || status === 403 || status === 422 ? 'rejected' : 'failed'
}
async function load() {
  loading.value = true
  try { apply(await props.gateway.profile(controller.signal)) }
  catch (error) { fail(error) }
  finally { loading.value = false }
}
async function saveProfile() {
  issue.value = undefined
  message.value = undefined
  busy.value = 'profile'
  try {
    const account = await props.gateway.saveProfile(first.value.trim(), last.value.trim(), controller.signal)
    apply(account)
    emit('profile', account)
    message.value = 'saved'
  } catch (error) { fail(error) }
  finally { busy.value = undefined }
}
async function changePassword() {
  issue.value = undefined
  message.value = undefined
  busy.value = 'password'
  try {
    await props.gateway.changePassword(current.value, next.value, controller.signal)
    message.value = 'changed'
  } catch (error) { fail(error) }
  finally {
    current.value = ''
    next.value = ''
    busy.value = undefined
  }
}

onMounted(load)
onBeforeUnmount(() => controller.abort())
</script>

<template>
  <div class="profile-cards">
    <p v-if="issue" role="alert" class="panel-alert">{{ copy[issue] }}</p>
    <p v-if="message" role="status" class="panel-message motion-enter">{{ copy[message] }}</p>
    <section class="panel-card" aria-labelledby="account-profile-title">
      <header class="panel-card-header"><h2 id="account-profile-title"><PhUserCircle :size="17" aria-hidden="true" /> {{ copy.profile }}</h2></header>
      <p v-if="loading" class="panel-message" role="status">{{ copy.loading }}</p>
      <form v-else-if="mobile" class="account-fields" @submit.prevent="saveProfile">
        <p class="panel-muted">{{ copy.phone }} <bdi dir="ltr">{{ mobile }}</bdi></p>
        <UiTextField id="account-first" v-model="first" :label="copy.first" type="text" autocomplete="given-name" />
        <UiTextField id="account-last" v-model="last" :label="copy.last" type="text" autocomplete="family-name" />
        <UiButton type="submit" :disabled="!!busy" :busy="busy === 'profile'">{{ copy.save }}</UiButton>
      </form>
    </section>
    <section class="panel-card" aria-labelledby="account-password-title">
      <header class="panel-card-header"><h2 id="account-password-title"><PhLockKey :size="17" aria-hidden="true" /> {{ copy.password }}</h2></header>
      <form class="account-fields" @submit.prevent="changePassword">
        <UiTextField id="account-current-password" v-model="current" :label="copy.old" type="password" autocomplete="current-password" />
        <UiTextField id="account-new-password" v-model="next" :label="copy.next" type="password" autocomplete="new-password" />
        <UiButton type="submit" :disabled="!!busy" :busy="busy === 'password'">{{ copy.change }}</UiButton>
      </form>
    </section>
  </div>
</template>

<style scoped>
.profile-cards { display: grid; gap: .65rem; }
.account-fields { display: grid; gap: .56rem; padding: .8rem; }
.account-fields .ui-button { justify-self: start; }
</style>
