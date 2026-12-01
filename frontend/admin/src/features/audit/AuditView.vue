<script setup lang="ts">
import { computed, onMounted, ref, useTemplateRef } from 'vue'
import { PhListChecks, PhMagnifyingGlass } from '@phosphor-icons/vue'
import { pageChoices } from '../../shared/http/pages'
import { asciiDigits } from '../../shared/locale/digits'
import PanelPagination from '../../shared/panel/PanelPagination.vue'
import { usePanelPage } from '../../shared/panel/page-resource'
import type { Locale } from '../../shared/preferences'
import CopyValue from '../../shared/ui/CopyValue.vue'
import UiButton from '../../shared/ui/UiButton.vue'
import UiSelect from '../../shared/ui/UiSelect.vue'
import UiTextField from '../../shared/ui/UiTextField.vue'
import type { AuditGateway } from './api'

const props = defineProps<{ locale: Locale; gateway: AuditGateway }>()
const copy = computed(() => props.locale === 'fa' ? {
  title: 'رویدادهای مدیریتی', intro: 'تغییر دسترسی‌ها و نشست‌های مدیران را بررسی کن.',
  search: 'جست‌وجو', actor: 'شناسهٔ مدیر', action: 'عملیات', all: 'همهٔ عملیات', target: 'هدف', date: 'زمان', filter: 'اعمال فیلتر',
  history: 'تاریخچه', empty: 'رویدادی با این فیلتر پیدا نشد.', loading: 'در حال دریافت رویدادها…',
  unavailable: 'دریافت رویدادها ممکن نشد.', forbidden: 'دسترسی مشاهدهٔ رویدادها را نداری.', copy: 'کپی شناسه',
} : {
  title: 'Admin audit', intro: 'Review recorded access changes and administrator session events.',
  search: 'Search', actor: 'Actor ID', action: 'Action', all: 'All actions', target: 'Target', date: 'Time', filter: 'Apply filters',
  history: 'Activity history', empty: 'No events match these filters.', loading: 'Loading events…',
  unavailable: 'Could not load audit events.', forbidden: 'You do not have access to audit events.', copy: 'Copy ID',
})
const actions = {
  'user.role.update': ['Account role changed', 'تغییر نقش حساب'],
  'role.scope.create': ['Permission added', 'افزودن مجوز'],
  'role.scope.update': ['Permission updated', 'تغییر مجوز'],
  'role.scope.remove': ['Permission removed', 'حذف مجوز'],
  'session.revoke': ['Session closed', 'بستن نشست'],
  'session.revoke_others': ['Other sessions closed', 'بستن نشست‌های دیگر'],
} as const
const label = (action: string, fallback = action) => actions[action as keyof typeof actions]?.[props.locale === 'fa' ? 1 : 0] ?? fallback
const heading = useTemplateRef('heading')
const q = ref('')
const actor = ref('')
const action = ref('all')
const filter = ref({ q: '', actor: '', action: '' })
const dates = computed(() => new Intl.DateTimeFormat(props.locale, { dateStyle: 'medium', timeStyle: 'short' }))
const { result, page, reading, issue, load } = usePanelPage(props.gateway.list)
const options = computed(() => [
  { value: 'all', label: copy.value.all },
  ...pageChoices(result.value, 'action').flatMap(({ id, label: fallback }) =>
    typeof id === 'string' ? [{ value: id, label: label(id, fallback) }] : []),
])

function search() {
  filter.value = { q: q.value.trim(), actor: asciiDigits(actor.value).trim(), action: action.value === 'all' ? '' : action.value }
  void load(filter.value)
}
onMounted(() => { heading.value?.focus(); search() })
</script>

<template>
  <main class="panel-page motion-enter" aria-labelledby="audit-title">
    <header class="panel-heading"><div><h1 id="audit-title" ref="heading" tabindex="-1">{{ copy.title }}</h1><p>{{ copy.intro }}</p></div></header>
    <form class="panel-toolbar audit-filters" @submit.prevent="search">
      <UiTextField id="audit-search" v-model="q" :label="copy.search" type="text" autocomplete="off" :required="false" />
      <UiTextField id="audit-actor" v-model="actor" :label="copy.actor" type="text" autocomplete="off" inputmode="numeric" :required="false" />
      <UiSelect v-model="action" :label="copy.action" :options="options" :dir="locale === 'fa' ? 'rtl' : 'ltr'" />
      <UiButton type="submit" :busy="reading"><template #icon><PhMagnifyingGlass :size="14" /></template>{{ copy.filter }}</UiButton>
    </form>
    <section class="panel-card" :aria-busy="reading" aria-labelledby="audit-history">
      <header class="panel-card-header"><h2 id="audit-history"><PhListChecks :size="17" /> {{ copy.history }}</h2></header>
      <p v-if="reading" class="panel-message" role="status">{{ copy.loading }}</p>
      <p v-else-if="issue" class="panel-alert" role="alert">{{ copy[issue] }}</p>
      <p v-else-if="!result?.rows.length" class="panel-message">{{ copy.empty }}</p>
      <div v-else class="panel-table-scroll">
        <table class="panel-table audit-table">
          <thead><tr><th scope="col">{{ copy.action }}</th><th scope="col">{{ copy.actor }}</th><th scope="col">{{ copy.target }}</th><th scope="col">{{ copy.date }}</th></tr></thead>
          <tbody>
            <tr v-for="event in result.rows" :key="event.id">
              <th scope="row">{{ label(event.action) }}</th>
              <td><CopyValue :value="event.actor" :label="copy.copy" :locale="locale" /></td>
              <td><CopyValue v-if="event.target" :value="event.target" :label="copy.copy" :locale="locale" /><span v-else>—</span></td>
              <td><time :datetime="event.at">{{ dates.format(new Date(event.at)) }}</time></td>
            </tr>
          </tbody>
        </table>
      </div>
      <PanelPagination v-if="result" :locale="locale" :page="page" :pages="result.pages" :previous="result.previous" :next="result.next" @change="load(filter, $event)" />
    </section>
  </main>
</template>

<style scoped>
.audit-filters { flex-wrap: wrap; }
.audit-filters .field { inline-size: min(100%, 12rem); }
.audit-table td { overflow-wrap: anywhere; }
</style>
