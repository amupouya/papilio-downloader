<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, shallowRef, useTemplateRef } from 'vue'
import { PhArrowRight, PhArrowsClockwise, PhChartBar, PhFiles, PhHardDrives, PhPaperPlaneTilt, PhRanking, PhUsers } from '@phosphor-icons/vue'
import { readIssue } from '../../shared/http/pages'
import ChannelMark from '../../shared/panel/ChannelMark.vue'
import { channelName, formatBytes } from '../../shared/panel/format'
import type { Locale } from '../../shared/preferences'
import UiButton from '../../shared/ui/UiButton.vue'
import UiSelect from '../../shared/ui/UiSelect.vue'
import { periods } from '../download-stats/api'
import type { DownloadStatsGateway, Period } from '../download-stats/api'
import { statsCopy } from '../download-stats/locales'
import { useDownloadStats } from '../download-stats/resource'
import StatsChart from '../download-stats/StatsChart.vue'
import type { ChannelStat, UsersGateway } from '../users/api'
import { overviewCopy } from './locales'

const props = defineProps<{ locale: Locale; users: UsersGateway; downloads: DownloadStatsGateway }>()
const copy = computed(() => overviewCopy[props.locale])
const labels = computed(() => statsCopy[props.locale])
const numbers = computed(() => new Intl.NumberFormat(props.locale))
const percent = computed(() => new Intl.NumberFormat(props.locale, { style: 'percent' }))
const heading = useTemplateRef('heading')
const period = ref<Period>('7d')
const options = computed(() => (Object.keys(periods) as Period[]).map(value => ({ value, label: labels.value[value] })))
const { range, stats, loading, issue, sources, sourceLoading, sourceIssue, refresh: refreshDownloads } = useDownloadStats(
  props.downloads, () => ({ period: period.value, channel: 'all' }),
)

const userCount = ref<number>()
const deliveries = shallowRef<ChannelStat[]>()
const countIssue = ref<ReturnType<typeof readIssue>>()
const deliveriesIssue = ref<ReturnType<typeof readIssue>>()
const reading = ref(false)
const delivered = computed(() => deliveries.value?.reduce((sum, source) => sum + source.count, 0))
const deliveredBytes = computed(() => deliveries.value?.reduce((sum, source) => sum + source.bytes, 0))
const controller = new AbortController()
const rankedSources = computed(() => sources.value?.slice(0, 5) ?? [])
const allSourceJobs = computed(() => sources.value?.reduce((sum, row) => sum + row.jobs, 0) || 1)
const metrics = computed(() => [
  { key: 'users', label: copy.value.users, value: userCount.value, issue: countIssue.value, icon: PhUsers, tone: 'neutral', note: copy.value.allTime },
  { key: 'jobs', label: labels.value.jobs, value: stats.value?.totals.jobs, issue: issue.value, icon: PhChartBar, tone: 'blue', note: labels.value[period.value] },
  { key: 'files', label: labels.value.files, value: stats.value?.totals.files, issue: issue.value, icon: PhFiles, tone: 'green', note: labels.value[period.value] },
  { key: 'bytes', label: labels.value.bytes, value: stats.value?.totals.bytes, issue: issue.value, icon: PhHardDrives, tone: 'purple', note: labels.value[period.value] },
])

async function refreshUsers() {
  if (reading.value) return
  reading.value = true
  countIssue.value = undefined
  deliveriesIssue.value = undefined
  const [users, channels] = await Promise.allSettled([
    props.users.count(controller.signal), props.users.stats(controller.signal),
  ])
  if (controller.signal.aborted) return
  userCount.value = users.status === 'fulfilled' ? users.value : undefined
  if (users.status === 'rejected') countIssue.value = readIssue(users.reason)
  deliveries.value = channels.status === 'fulfilled' ? channels.value.slice().sort((a, b) => b.count - a.count) : undefined
  if (channels.status === 'rejected') deliveriesIssue.value = readIssue(channels.reason)
  reading.value = false
}

function refresh() {
  refreshDownloads()
  void refreshUsers()
}

onMounted(() => { heading.value?.focus(); void refreshUsers() })
onBeforeUnmount(() => controller.abort())
</script>

<template>
  <main class="panel-page motion-enter overview" aria-labelledby="overview-title">
    <header class="panel-heading">
      <div><h1 id="overview-title" ref="heading" tabindex="-1">{{ copy.title }}</h1><p>{{ copy.description }}</p></div>
      <div class="overview-controls">
        <UiSelect v-model="period" :label="labels.range" :options="options" :dir="locale === 'fa' ? 'rtl' : 'ltr'" />
        <UiButton variant="secondary" :busy="reading || loading" @click="refresh">
          <template #icon><PhArrowsClockwise :size="15" aria-hidden="true" /></template>{{ copy.refresh }}
        </UiButton>
      </div>
    </header>

    <div class="overview-metrics" :aria-busy="reading || loading">
      <article v-for="metric in metrics" :key="metric.key" class="panel-card overview-metric" :aria-labelledby="'overview-' + metric.key">
        <div><span class="metric-icon" :data-tone="metric.tone"><component :is="metric.icon" :size="17" aria-hidden="true" /></span>
          <h2 :id="'overview-' + metric.key">{{ metric.label }}</h2>
        </div>
        <strong v-if="metric.value !== undefined"><bdi>{{ metric.key === 'bytes' ? formatBytes(metric.value, locale) : numbers.format(metric.value) }}</bdi></strong>
        <p v-else class="panel-muted">{{ metric.issue === 'forbidden' ? copy.forbidden : metric.issue ? copy.unavailable : copy.loading }}</p>
        <small>{{ metric.note }}</small>
      </article>
    </div>

    <section aria-labelledby="overview-activity">
      <header class="overview-section-head">
        <h2 id="overview-activity">{{ copy.outcome }}</h2>
        <a href="#/stats" class="panel-link">{{ copy.openStats }}<PhArrowRight class="directional-icon" :size="14" aria-hidden="true" /></a>
      </header>
      <div class="overview-panels">
        <p v-if="issue" class="panel-card panel-alert" role="alert">{{ labels[issue] }}</p>
        <p v-else-if="loading" class="panel-card panel-message" role="status">{{ labels.loading }}</p>
        <p v-else-if="!stats?.points.length" class="panel-card panel-message">{{ labels.empty }}</p>
        <StatsChart v-else :locale="locale" :points="stats.points" :range="range" />
        <section class="panel-card source-card" aria-labelledby="overview-top-sources">
          <header class="panel-card-header"><h2 id="overview-top-sources"><span class="metric-icon" data-tone="purple"><PhRanking :size="17" aria-hidden="true" /></span>{{ copy.top }}</h2></header>
          <p v-if="sourceIssue" class="panel-alert" role="alert">{{ labels[sourceIssue] }}</p>
          <p v-else-if="sourceLoading" class="panel-message" role="status">{{ labels.loading }}</p>
          <p v-else-if="!rankedSources.length" class="panel-message">{{ labels.noSources }}</p>
          <ol v-else class="source-ranking" aria-describedby="overview-source-share">
            <li v-for="(source, index) in rankedSources" :key="source.channel ?? ''" class="channel-tone" :data-channel="source.channel" :style="{ '--source-index': index }">
              <ChannelMark :channel="source.channel" />
              <div class="source-info">
                <div class="source-label"><bdi>{{ source.channel ? channelName(source.channel, locale) : copy.unknown }}</bdi>
                  <span>{{ percent.format(source.jobs / allSourceJobs) }}</span>
                </div>
                <div class="source-track" aria-hidden="true">
                  <span :style="{ inlineSize: (100 * source.jobs / allSourceJobs) + '%' }"></span>
                </div>
              </div>
              <strong>{{ numbers.format(source.jobs) }}</strong>
            </li>
          </ol>
          <p v-if="rankedSources.length" id="overview-source-share" class="source-caption">{{ copy.share }}</p>
        </section>
      </div>
    </section>

    <section class="panel-card overview-deliveries" aria-labelledby="overview-telegram-deliveries">
      <header class="panel-card-header">
        <h2 id="overview-telegram-deliveries"><span class="metric-icon"><PhPaperPlaneTilt :size="17" aria-hidden="true" /></span>{{ copy.deliveries }}</h2>
        <dl v-if="delivered !== undefined && deliveredBytes !== undefined" class="delivery-totals">
          <div><dt>{{ copy.delivered }}</dt><dd>{{ numbers.format(delivered) }}</dd></div>
          <div><dt>{{ copy.deliveredBytes }}</dt><dd>{{ formatBytes(deliveredBytes, locale) }}</dd></div>
        </dl>
      </header>
      <p v-if="deliveriesIssue" class="panel-alert" role="alert">{{ copy[deliveriesIssue] }}</p>
      <p v-else-if="!deliveries" class="panel-message" role="status">{{ copy.loading }}</p>
      <p v-else-if="!deliveries.length" class="panel-message">{{ copy.empty }}</p>
      <div v-else class="panel-table-scroll">
        <table class="panel-table" aria-labelledby="overview-telegram-deliveries">
          <thead><tr><th scope="col">{{ copy.source }}</th><th scope="col">{{ copy.delivered }}</th><th scope="col">{{ copy.deliveredBytes }}</th></tr></thead>
          <tbody><tr v-for="row in deliveries" :key="row.channel">
            <td><span class="source-name"><ChannelMark :channel="row.channel" /><bdi>{{ channelName(row.channel, locale) }}</bdi></span></td>
            <td>{{ numbers.format(row.count) }}</td><td>{{ formatBytes(row.bytes, locale) }}</td>
          </tr></tbody>
        </table>
      </div>
    </section>
  </main>
</template>

<style scoped src="./overview.css"></style>
