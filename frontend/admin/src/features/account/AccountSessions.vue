<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, shallowRef } from 'vue'
import { PhDevices } from '@phosphor-icons/vue'
import PanelPagination from '../../shared/panel/PanelPagination.vue'
import { usePanelPage } from '../../shared/panel/page-resource'
import type { Locale } from '../../shared/preferences'
import CopyValue from '../../shared/ui/CopyValue.vue'
import UiButton from '../../shared/ui/UiButton.vue'
import type { AccountGateway, AccountSessionRecord } from './api'

const props = defineProps<{ locale: Locale; gateway: AccountGateway }>()
const emit = defineEmits<{ revoked: [] }>()
const copy = computed(() => props.locale === 'fa' ? {
  title: 'نشست‌ها', current: 'این دستگاه', unknown: 'دستگاه نامشخص', last: 'آخرین فعالیت', expires: 'انقضا', copy: 'کپی شناسهٔ نشست',
  close: 'بستن نشست', others: 'بستن نشست‌های دیگر', confirm: 'تأیید بستن', cancel: 'انصراف', question: 'این عملیات دسترسی نشست انتخاب‌شده را می‌بندد.',
  loading: 'در حال دریافت نشست‌ها…', unavailable: 'دریافت نشست‌ها ممکن نشد.', forbidden: 'دسترسی مشاهدهٔ نشست‌ها را نداری.',
  empty: 'نشست فعالی نیست.', closed: 'نشست بسته شد.', error: 'بستن نشست تأیید نشد.',
} : {
  title: 'Sessions', current: 'This device', unknown: 'Unknown device', last: 'Last active', expires: 'Expires', copy: 'Copy session ID',
  close: 'Close session', others: 'Close other sessions', confirm: 'Confirm closure', cancel: 'Cancel', question: 'This will end access from the selected session or sessions.',
  loading: 'Loading sessions…', unavailable: 'Could not load sessions.', forbidden: 'You do not have access to review sessions.',
  empty: 'No active sessions.', closed: 'Session access closed.', error: 'Session closure could not be confirmed.',
})
const date = computed(() => new Intl.DateTimeFormat(props.locale, { dateStyle: 'medium', timeStyle: 'short' }))
const { result, page, issue, reading, load } = usePanelPage(props.gateway.sessions)
const selection = shallowRef<AccountSessionRecord | 'others'>()
const busy = ref(false)
const message = ref<'closed' | 'error'>()
const controller = new AbortController()

async function close() {
  const target = selection.value
  if (!target) return
  busy.value = true
  message.value = undefined
  try {
    if (target === 'others') await props.gateway.closeOthers(controller.signal)
    else await props.gateway.closeSession(target.id, controller.signal)
    selection.value = undefined
    if (target !== 'others' && target.current) emit('revoked')
    else {
      message.value = 'closed'
      await load(undefined)
    }
  } catch {
    if (!controller.signal.aborted) message.value = 'error'
  } finally { busy.value = false }
}

onMounted(() => { void load(undefined) })
onBeforeUnmount(() => controller.abort())
</script>

<template>
  <section class="panel-card" aria-labelledby="account-sessions-title">
    <header class="panel-card-header"><h2 id="account-sessions-title"><PhDevices :size="17" aria-hidden="true" /> {{ copy.title }}</h2>
      <UiButton v-if="result && result.total > 1" variant="secondary" :disabled="busy" @click="selection = 'others'">{{ copy.others }}</UiButton>
    </header>
    <div v-if="selection" class="session-confirm motion-enter">
      <p>{{ copy.question }}</p>
      <UiButton variant="secondary" :disabled="busy" @click="selection = undefined">{{ copy.cancel }}</UiButton>
      <UiButton :busy="busy" @click="close">{{ copy.confirm }}</UiButton>
    </div>
    <p v-if="message" :role="message === 'error' ? 'alert' : 'status'" :class="message === 'error' ? 'panel-alert' : 'panel-message'">{{ copy[message] }}</p>
    <p v-if="reading" class="panel-message" role="status">{{ copy.loading }}</p>
    <p v-else-if="issue" class="panel-alert" role="alert">{{ copy[issue] }}</p>
    <p v-else-if="!result?.rows.length" class="panel-message">{{ copy.empty }}</p>
    <ul v-else class="session-list">
      <li v-for="session in result.rows" :key="session.id">
        <div><span v-if="session.current" class="panel-pill" data-tone="working">{{ copy.current }}</span>
          <p><bdi>{{ session.agent ?? copy.unknown }}</bdi></p>
          <CopyValue :locale="locale" :value="session.id" :label="copy.copy" />
          <small>{{ copy.last }} · <time :datetime="session.lastSeen">{{ date.format(new Date(session.lastSeen)) }}</time></small>
          <small>{{ copy.expires }} · <time :datetime="session.expires">{{ date.format(new Date(session.expires)) }}</time></small>
        </div>
        <UiButton variant="secondary" :disabled="busy" @click="selection = session">{{ copy.close }}</UiButton>
      </li>
    </ul>
    <PanelPagination v-if="result" :locale="locale" :page="page" :pages="result.pages" :previous="result.previous" :next="result.next" @change="load(undefined, $event)" />
  </section>
</template>

<style scoped>
.session-list { display: grid; list-style: none; margin: 0; padding: 0; }
.session-list li { display: flex; justify-content: space-between; flex-wrap: wrap; align-items: center; gap: .5rem; padding: .7rem .8rem; font-size: .82rem; overflow-wrap: anywhere; }
.session-list li + li { border-block-start: 1px solid var(--line); }
.session-list small { display: block; color: var(--muted); margin-block-start: .1rem; }
.session-confirm { padding: .65rem .8rem; background: var(--danger-soft); display: flex; align-items: center; flex-wrap: wrap; gap: .45rem; font-size: .81rem; }
</style>
