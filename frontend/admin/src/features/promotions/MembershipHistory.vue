<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, shallowRef } from 'vue'
import { AdminHttpError } from '../../shared/http/admin'
import { asciiDigits } from '../../shared/locale/digits'
import PanelPagination from '../../shared/panel/PanelPagination.vue'
import { usePanelPage } from '../../shared/panel/page-resource'
import type { Locale } from '../../shared/preferences'
import CopyValue from '../../shared/ui/CopyValue.vue'
import UiButton from '../../shared/ui/UiButton.vue'
import UiTextField from '../../shared/ui/UiTextField.vue'
import type { Membership, PromotionChannel, PromotionGateway } from './contracts'

const props = defineProps<{ botId: number; channel: PromotionChannel; gateway: PromotionGateway; locale: Locale }>()
const emit = defineEmits<{ close: [] }>()
const copy = computed(() => props.locale === 'fa' ? {
  title: 'تاریخچهٔ عضویت', user: 'شناسهٔ تلگرام', submit: 'بررسی', close: 'بستن تاریخچه', current: 'آخرین وضعیت',
  yes: 'عضو', no: 'خارج از چنل', invalid: 'شناسه باید عدد مثبت باشد.', unknown: 'هنوز وضعیتی برای این کاربر ثبت نشده.',
  empty: 'تغییر عضویتی ثبت نشده.', loading: 'در حال دریافت…', forbidden: 'به داده‌های عضویت دسترسی نداری.',
  unavailable: 'دریافت دادهٔ عضویت ممکن نشد.', id: 'کپی شناسهٔ تلگرام',
  chat: 'کپی شناسهٔ چت چنل',
} : {
  title: 'Membership history', user: 'Telegram user ID', submit: 'Look up', close: 'Close history', current: 'Latest observed status',
  yes: 'Member', no: 'Not a member', invalid: 'Enter a positive Telegram ID.', unknown: 'No status has been recorded for this user.',
  empty: 'No membership changes recorded.', loading: 'Loading…', forbidden: 'You do not have access to memberships.',
  unavailable: 'Could not retrieve membership data.', id: 'Copy Telegram ID',
  chat: 'Copy channel chat ID',
})
const raw = ref('')
const selected = ref('')
const invalid = ref(false)
const current = shallowRef<Membership | null>()
const channel = shallowRef(props.channel)
const currentIssue = ref<'forbidden' | 'unavailable'>()
const dates = computed(() => new Intl.DateTimeFormat(props.locale, { dateStyle: 'medium', timeStyle: 'short' }))
const { result, page, issue, reading, load } = usePanelPage(
  (id: string, target, signal) => props.gateway.memberships(props.botId, props.channel.id, id, target, signal),
)
let lookup: AbortController | undefined
const details = new AbortController()

async function find() {
  const id = asciiDigits(raw.value).trim()
  invalid.value = !!id && !/^[1-9][0-9]{0,18}$/.test(id)
  if (invalid.value) return
  lookup?.abort()
  currentIssue.value = undefined
  current.value = undefined
  selected.value = id
  void load(id)
  if (!id) return
  const active = new AbortController()
  lookup = active
  try {
    const status = await props.gateway.membership(props.botId, props.channel.id, id, active.signal)
    if (!active.signal.aborted) current.value = status
  } catch (error) {
    if (active.signal.aborted) return
    const status = error instanceof AdminHttpError ? error.status : undefined
    if (status === 404) current.value = null
    else currentIssue.value = status === 403 ? 'forbidden' : 'unavailable'
  }
}
onMounted(async () => {
  void find()
  try { channel.value = await props.gateway.get(props.botId, props.channel.id, details.signal) }
  catch { /* The membership routes report their own availability. */ }
})
onBeforeUnmount(() => { lookup?.abort(); details.abort() })
</script>
<template>
  <section class="panel-card motion-enter membership" aria-labelledby="promotion-history">
    <header class="panel-card-header"><div><h2 id="promotion-history">{{ copy.title }} · <bdi>{{ channel.title }}</bdi></h2>
      <CopyValue v-if="channel.chatId !== null" :value="channel.chatId" :locale="locale" :label="copy.chat" />
    </div>
      <UiButton variant="secondary" @click="emit('close')">{{ copy.close }}</UiButton>
    </header>
    <form class="panel-toolbar" @submit.prevent="find">
      <UiTextField id="membership-user" v-model="raw" :label="copy.user" type="text" inputmode="numeric" autocomplete="off" direction="ltr" :required="false" :error="invalid ? copy.invalid : undefined" />
      <UiButton type="submit" :busy="reading">{{ copy.submit }}</UiButton>
    </form>
    <p v-if="current" class="panel-message" role="status">{{ copy.current }} · {{ current.member ? copy.yes : copy.no }} · {{ dates.format(new Date(current.at)) }}</p>
    <p v-else-if="current === null" class="panel-message">{{ copy.unknown }}</p>
    <p v-else-if="currentIssue" class="panel-alert" role="alert">{{ copy[currentIssue] }}</p>
    <p v-if="reading" class="panel-message" role="status">{{ copy.loading }}</p>
    <p v-else-if="issue" class="panel-alert" role="alert">{{ copy[issue] }}</p>
    <p v-else-if="!result?.rows.length" class="panel-message">{{ copy.empty }}</p>
    <ul v-else>
      <li v-for="row in result.rows" :key="row.id">
        <CopyValue :value="row.userId" :locale="locale" :label="copy.id" />
        <span class="panel-pill">{{ row.member ? copy.yes : copy.no }}</span>
        <time :datetime="row.at">{{ dates.format(new Date(row.at)) }}</time>
      </li>
    </ul>
    <PanelPagination v-if="result" :locale="locale" :page="page" :pages="result.pages" :previous="result.previous" :next="result.next" @change="load(selected, $event)" />
  </section>
</template>
<style scoped>
.membership { margin-block-start: .6rem; }
.membership .panel-toolbar { padding: .65rem .75rem 0; }
.membership ul { margin: 0; padding: .2rem .75rem .65rem; list-style: none; }
.membership li { display: flex; align-items: center; flex-wrap: wrap; gap: .48rem; padding-block: .35rem; font-size: .78rem; }
</style>
