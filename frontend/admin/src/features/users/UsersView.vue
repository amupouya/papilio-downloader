<script setup lang="ts">
import { computed, onMounted, ref, useTemplateRef } from 'vue'
import { PhArrowRight, PhMagnifyingGlass, PhX } from '@phosphor-icons/vue'
import type { Locale } from '../../shared/preferences'
import { asciiDigits } from '../../shared/locale/digits'
import CopyValue from '../../shared/ui/CopyValue.vue'
import UiButton from '../../shared/ui/UiButton.vue'
import UiTextField from '../../shared/ui/UiTextField.vue'
import PanelPagination from '../../shared/panel/PanelPagination.vue'
import { formatBytes } from '../../shared/panel/format'
import { usePanelPage } from '../../shared/panel/page-resource'
import type { ProfileQuery, UsersGateway } from './api'
import UserUsage from './UserUsage.vue'

const props = defineProps<{ locale: Locale; gateway: UsersGateway }>()
const copy = computed(() => props.locale === 'fa' ? {
  title: 'کاربران بات', description: 'کاربران ثبت‌شده و مصرف تأییدشدهٔ هر حساب.',
  search: 'جست‌وجوی کاربران', searchAction: 'جست‌وجو', clear: 'پاک‌کردن جست‌وجو', users: 'فهرست کاربران',
  name: 'نام', telegramId: 'شناسهٔ تلگرام', lastStart: 'آخرین شروع', count: 'دانلودها',
  profile: 'پروفایل', copyProfile: 'کپی شناسهٔ پروفایل', copyTelegram: 'کپی شناسهٔ تلگرام',
  findIds: 'شناسه‌های پروفایل', badId: 'شناسه باید عدد مثبت باشد.', usage: 'گزارش مصرف',
  bytes: 'حجم', action: 'عملیات', jobs: 'درخواست‌ها', unavailableValue: 'نامشخص',
  loading: 'در حال دریافت کاربران…', empty: 'کاربری پیدا نشد.',
  forbidden: 'این حساب دسترسی مشاهدهٔ کاربران رو نداره.', unavailable: 'دریافت کاربران ممکن نشد.', retry: 'تلاش دوباره',
} : {
  title: 'Bot users', description: 'Registered users and their confirmed download usage.',
  search: 'Search users', searchAction: 'Search', clear: 'Clear search', users: 'User list',
  name: 'Name', telegramId: 'Telegram ID', lastStart: 'Last start', count: 'Downloads',
  profile: 'Profile', copyProfile: 'Copy profile ID', copyTelegram: 'Copy Telegram ID',
  findIds: 'Profile IDs', badId: 'Enter positive numeric IDs.', usage: 'Usage',
  bytes: 'Volume', action: 'Actions', jobs: 'Downloads', unavailableValue: 'Unknown',
  loading: 'Loading users…', empty: 'No users found.',
  forbidden: 'This account does not have access to view users.', unavailable: 'Could not load users.', retry: 'Retry',
})
const numbers = computed(() => new Intl.NumberFormat(props.locale))
const dates = computed(() => new Intl.DateTimeFormat(props.locale, { dateStyle: 'medium', timeStyle: 'short' }))
const heading = useTemplateRef('heading')
const search = ref('')
const ids = ref('')
const invalid = ref(false)
const selected = ref<ProfileQuery>({ search: '' })
const usage = ref<{ id: number; name: string }>()
const { result, page, reading, issue, load } = usePanelPage(props.gateway.list)

function submit(clear = false) {
  if (clear) { search.value = ''; ids.value = '' }
  const profileIds = asciiDigits(ids.value).split(/[,،\s]+/).filter(Boolean)
  invalid.value = profileIds.some(id => !/^[1-9][0-9]{0,18}$/.test(id))
  if (invalid.value) return
  selected.value = { search: search.value.trim(), ids: profileIds }
  usage.value = undefined
  void load(selected.value)
}

onMounted(() => { heading.value?.focus(); void load(selected.value) })
</script>

<template>
  <main class="panel-page motion-enter" aria-labelledby="users-title">
    <header class="panel-heading">
      <div><h1 id="users-title" ref="heading" tabindex="-1">{{ copy.title }}</h1><p>{{ copy.description }}</p></div>
    </header>
    <form class="panel-toolbar" @submit.prevent="submit()">
      <UiTextField id="users-search" v-model="search" :label="copy.search" type="text" autocomplete="off" direction="auto" :required="false">
        <template #icon><PhMagnifyingGlass :size="15" /></template>
      </UiTextField>
      <UiTextField id="profile-ids-filter" v-model="ids" :label="copy.findIds" type="text" autocomplete="off" direction="ltr"
        :required="false" :error="invalid ? copy.badId : undefined" />
      <UiButton type="submit" :busy="reading">{{ copy.searchAction }}</UiButton>
      <button v-if="search || ids || selected.search || selected.ids?.length" type="button" class="control icon-control"
        :aria-label="copy.clear" :title="copy.clear" :disabled="reading" @click="submit(true)"
      ><PhX :size="14" aria-hidden="true" /></button>
    </form>
    <section class="panel-card" :aria-busy="reading" aria-labelledby="users-list">
      <header class="panel-card-header">
        <h2 id="users-list">{{ copy.users }}</h2>
        <span v-if="result" class="panel-pill">{{ numbers.format(result.total) }}</span>
        <UiButton v-if="issue === 'unavailable'" variant="secondary" @click="load(selected, page)">{{ copy.retry }}</UiButton>
      </header>
      <p v-if="reading" class="panel-message" role="status">{{ copy.loading }}</p>
      <p v-else-if="issue" class="panel-alert" role="alert">{{ copy[issue] }}</p>
      <p v-else-if="result && !result.rows.length" class="panel-message">{{ copy.empty }}</p>
      <div v-else-if="result" class="panel-table-scroll">
        <table class="panel-table" aria-labelledby="users-list">
          <thead><tr>
            <th scope="col">{{ copy.name }}</th><th scope="col" class="panel-wide">{{ copy.telegramId }}</th>
            <th scope="col">{{ copy.count }}</th><th scope="col" class="panel-wide">{{ copy.bytes }}</th>
            <th scope="col" class="panel-wide">{{ copy.lastStart }}</th><th scope="col">{{ copy.action }}</th>
          </tr></thead>
          <tbody>
            <tr v-for="user in result.rows" :key="user.id">
              <td>
                <strong><bdi>{{ user.name }}</bdi></strong>
                <small>{{ copy.profile }} <CopyValue :value="user.id" :label="copy.copyProfile" :locale="locale" /><template v-if="user.username"> · <bdi dir="ltr">@{{ user.username }}</bdi></template></small>
                <small class="user-mobile-telegram">{{ copy.telegramId }} <CopyValue :value="user.telegramId" :label="copy.copyTelegram" :locale="locale" /></small>
              </td>
              <td class="panel-wide"><CopyValue class="telegram-id" :value="user.telegramId" :label="copy.copyTelegram" :locale="locale" /></td>
              <td>
                {{ user.usage ? numbers.format(user.usage.count) : copy.unavailableValue }}
                <small v-if="user.usage" class="user-mobile-volume">{{ formatBytes(user.usage.bytes, locale) }}</small>
              </td>
              <td class="panel-wide">{{ user.usage ? formatBytes(user.usage.bytes, locale) : copy.unavailableValue }}</td>
              <td class="panel-wide">
                <time v-if="user.lastStart" :datetime="user.lastStart">{{ dates.format(new Date(user.lastStart)) }}</time>
                <span v-else>{{ copy.unavailableValue }}</span>
              </td>
              <td><div class="user-row-actions">
                <a class="panel-link" :href="'#/downloads/' + user.id">{{ copy.jobs }}<PhArrowRight class="directional-icon" :size="13" aria-hidden="true" /></a>
                <button type="button" class="panel-link user-usage-button" :aria-expanded="usage?.id === user.id" @click="usage = usage?.id === user.id ? undefined : user">{{ copy.usage }}</button>
              </div></td>
            </tr>
          </tbody>
        </table>
      </div>
      <PanelPagination v-if="result" :locale="locale" :page="page" :pages="result.pages"
        :previous="result.previous" :next="result.next" @change="target => load(selected, target)" />
    </section>
    <UserUsage v-if="usage" :key="usage.id" :id="usage.id" :name="usage.name" :locale="locale" :gateway="gateway" @close="usage = undefined" />
  </main>
</template>

<style scoped>
.panel-table td .user-mobile-volume, .panel-table td .user-mobile-telegram { display: none; }
.user-row-actions { display: grid; gap: .24rem; justify-items: start; }
.user-usage-button { padding: 0; border: 0; background: transparent; }
@media (max-width: 640px) {
  .panel-table td .user-mobile-volume, .panel-table td .user-mobile-telegram { display: block; }
}
</style>
