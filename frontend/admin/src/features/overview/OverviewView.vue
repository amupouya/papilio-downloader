<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, shallowRef, useTemplateRef } from 'vue'
import { PhArrowsClockwise, PhDownloadSimple, PhHardDrives, PhUsers } from '@phosphor-icons/vue'
import type { Locale } from '../../shared/preferences'
import UiButton from '../../shared/ui/UiButton.vue'
import { readIssue } from '../../shared/http/pages'
import { channelName, formatBytes } from '../../shared/panel/format'
import type { ChannelStat, UsersGateway } from '../users/api'

const props = defineProps<{ locale: Locale; users: UsersGateway }>()
const copy = computed(() => props.locale === 'fa' ? {
  title: 'نمای کلی', description: 'آمار ثبت‌شدهٔ کاربران و دانلودهای تأییدشده.',
  users: 'کاربران ثبت‌شده', count: 'دانلودهای تأییدشده', volume: 'حجم دانلودها', channels: 'دانلودها بر اساس منبع',
  channel: 'منبع', empty: 'هنوز دانلود تأییدشده‌ای ثبت نشده.', refresh: 'بازخوانی', loading: 'در حال دریافت…',
  forbidden: 'دسترسی نداری', unavailable: 'در دسترس نیست',
} : {
  title: 'Overview', description: 'Registered users and confirmed downloads across all sources.',
  users: 'Registered users', count: 'Confirmed downloads', volume: 'Download volume', channels: 'Downloads by source',
  channel: 'Source', empty: 'No confirmed downloads yet.', refresh: 'Refresh', loading: 'Loading…',
  forbidden: 'Access denied', unavailable: 'Unavailable',
})
const numbers = computed(() => new Intl.NumberFormat(props.locale))
const heading = useTemplateRef('heading')
const userCount = ref<number>()
const stats = shallowRef<ChannelStat[]>()
const countIssue = ref<'forbidden' | 'unavailable'>()
const statsIssue = ref<'forbidden' | 'unavailable'>()
const reading = ref(false)
const count = computed(() => stats.value?.reduce((sum, source) => sum + source.count, 0))
const bytes = computed(() => stats.value?.reduce((sum, source) => sum + source.bytes, 0))
const controller = new AbortController()

async function refresh() {
  reading.value = true
  countIssue.value = undefined
  statsIssue.value = undefined
  const [users, channels] = await Promise.allSettled([props.users.count(controller.signal), props.users.stats(controller.signal)])
  if (controller.signal.aborted) return
  userCount.value = users.status === 'fulfilled' ? users.value : undefined
  if (users.status === 'rejected') countIssue.value = readIssue(users.reason)
  stats.value = channels.status === 'fulfilled' ? channels.value.slice().sort((a, b) => b.count - a.count) : undefined
  if (channels.status === 'rejected') statsIssue.value = readIssue(channels.reason)
  reading.value = false
}

onMounted(() => { heading.value?.focus(); void refresh() })
onBeforeUnmount(() => controller.abort())
</script>

<template>
  <main class="panel-page motion-enter" aria-labelledby="overview-title">
    <header class="panel-heading">
      <div><h1 id="overview-title" ref="heading" tabindex="-1">{{ copy.title }}</h1><p>{{ copy.description }}</p></div>
      <UiButton variant="secondary" :busy="reading" @click="refresh">
        <template #icon><PhArrowsClockwise :size="15" aria-hidden="true" /></template>{{ copy.refresh }}
      </UiButton>
    </header>
    <div class="overview-metrics" :aria-busy="reading">
      <article class="panel-card overview-metric"><PhUsers :size="18" aria-hidden="true" /><h2>{{ copy.users }}</h2>
        <strong v-if="userCount !== undefined">{{ numbers.format(userCount) }}</strong>
        <p v-else class="panel-muted">{{ countIssue ? copy[countIssue] : copy.loading }}</p>
      </article>
      <article class="panel-card overview-metric"><PhDownloadSimple :size="18" aria-hidden="true" /><h2>{{ copy.count }}</h2>
        <strong v-if="count !== undefined">{{ numbers.format(count) }}</strong>
        <p v-else class="panel-muted">{{ statsIssue ? copy[statsIssue] : copy.loading }}</p>
      </article>
      <article class="panel-card overview-metric"><PhHardDrives :size="18" aria-hidden="true" /><h2>{{ copy.volume }}</h2>
        <strong v-if="bytes !== undefined">{{ formatBytes(bytes, locale) }}</strong>
        <p v-else class="panel-muted">{{ statsIssue ? copy[statsIssue] : copy.loading }}</p>
      </article>
    </div>
    <section class="panel-card" aria-labelledby="source-title">
      <header class="panel-card-header"><h2 id="source-title">{{ copy.channels }}</h2></header>
      <p v-if="statsIssue" class="panel-alert" role="alert">{{ copy[statsIssue] }}</p>
      <p v-else-if="!stats" class="panel-message" role="status">{{ copy.loading }}</p>
      <p v-else-if="!stats.length" class="panel-message">{{ copy.empty }}</p>
      <div v-else class="panel-table-scroll">
        <table class="panel-table overview-table" aria-labelledby="source-title">
          <thead><tr><th scope="col">{{ copy.channel }}</th><th scope="col">{{ copy.count }}</th><th scope="col">{{ copy.volume }}</th></tr></thead>
          <tbody><tr v-for="row in stats" :key="row.channel">
            <td><bdi>{{ channelName(row.channel, locale) }}</bdi></td>
            <td>{{ numbers.format(row.count) }}<span class="overview-bar" aria-hidden="true" :style="{ width: (count ? 100 * row.count / count : 0) + '%' }"></span></td>
            <td>{{ formatBytes(row.bytes, locale) }}</td>
          </tr></tbody>
        </table>
      </div>
    </section>
  </main>
</template>

<style scoped>
.overview-metrics { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: .65rem; margin-block-end: .85rem; }
.overview-metric { display: grid; grid-template-columns: auto minmax(0, 1fr); align-items: center; gap: .48rem; padding: .8rem; }
.overview-metric svg { color: var(--accent); }
.overview-metric h2 { color: var(--muted); font-size: .78rem; font-weight: 630; }
.overview-metric strong, .overview-metric p { grid-column: 1 / -1; }
.overview-metric strong { font-size: clamp(1.05rem, 2.35vw, 1.48rem); font-weight: 680; font-variant-numeric: tabular-nums; }
.overview-table td:nth-child(2) { inline-size: 37%; }
.overview-bar { display: block; block-size: 3px; border-radius: 5px; margin-block-start: .21rem; background: var(--accent); opacity: .62; }
@media (max-width: 460px) {
  .overview-metrics { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: .45rem; }
  .overview-metric:last-child { grid-column: 1 / -1; }
  .overview-metric { padding: .62rem; }
}
</style>
