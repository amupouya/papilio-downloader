<script setup lang="ts">
import { computed, onMounted, ref, useTemplateRef } from 'vue'
import { PhChartBar, PhDatabase, PhFiles, PhRanking } from '@phosphor-icons/vue'
import ChannelMark from '../../shared/panel/ChannelMark.vue'
import { channelName, formatBytes } from '../../shared/panel/format'
import type { Locale } from '../../shared/preferences'
import UiButton from '../../shared/ui/UiButton.vue'
import UiSelect from '../../shared/ui/UiSelect.vue'
import { channels, periods } from './api'
import type { DownloadStatsGateway, Period } from './api'
import { statsCopy } from './locales'
import { useDownloadStats } from './resource'
import { outcomes } from './series'
import StatsChart from './StatsChart.vue'

const props = defineProps<{ locale: Locale; gateway: DownloadStatsGateway }>()
const copy = computed(() => statsCopy[props.locale])
const direction = computed(() => props.locale === 'fa' ? 'rtl' : 'ltr')
const numbers = computed(() => new Intl.NumberFormat(props.locale))
const channelOptions = computed(() => [
  { value: 'all', label: copy.value.all },
  ...channels.map(channel => ({ value: channel, label: channelName(channel, props.locale) })),
])
const rangeOptions = computed(() => (Object.keys(periods) as Period[]).map(value => ({ value, label: copy.value[value] })))
const metrics = [
  { key: 'jobs', icon: PhChartBar }, { key: 'files', icon: PhFiles }, { key: 'bytes', icon: PhDatabase },
] as const

const heading = useTemplateRef('heading')
const period = ref<Period>('7d')
const source = ref('all')
const { range, stats, loading, issue, sources, sourceLoading, sourceIssue, refresh } = useDownloadStats(
  props.gateway, () => ({ period: period.value, channel: source.value }),
)

onMounted(() => heading.value?.focus())
</script>

<template>
  <main class="panel-page motion-enter" aria-labelledby="stats-title" :aria-busy="loading">
    <header class="panel-heading stats-heading">
      <div><h1 id="stats-title" ref="heading" tabindex="-1">{{ copy.title }}</h1><p>{{ copy.description }}</p></div>
      <div class="stats-filters">
        <UiSelect v-model="period" :label="copy.range" :options="rangeOptions" :dir="direction" />
        <UiSelect v-model="source" :label="copy.channel" :options="channelOptions" :dir="direction">
          <template #option-prefix="{ value }">
            <ChannelMark v-if="value !== 'all'" :channel="value" class="filter-mark" />
          </template>
        </UiSelect>
      </div>
    </header>
    <p v-if="loading" role="status" class="panel-message panel-card">{{ copy.loading }}</p>
    <div v-else-if="issue" role="alert" class="panel-alert panel-card">
      {{ copy[issue] }} <UiButton v-if="issue === 'unavailable'" variant="secondary" @click="refresh">{{ copy.retry }}</UiButton>
    </div>
    <template v-else-if="stats">
      <dl class="stats-metrics">
        <div v-for="metric in metrics" :key="metric.key" class="panel-card">
          <dt><span class="stats-icon" :data-metric="metric.key"><component :is="metric.icon" :size="16" aria-hidden="true" /></span>{{ copy[metric.key] }}</dt>
          <dd>{{ metric.key === 'bytes' ? formatBytes(stats.totals.bytes, locale) : numbers.format(stats.totals[metric.key]) }}</dd>
        </div>
      </dl>
      <p v-if="!stats.points.length" class="panel-message panel-card">{{ copy.empty }}</p>
      <StatsChart v-else class="stats-charts" :locale="locale" :points="stats.points" :range="range" />
    </template>
    <section class="panel-card" aria-labelledby="channel-stats-title">
      <header class="panel-card-header"><h2 id="channel-stats-title"><span class="stats-icon" data-metric="bytes"><PhRanking :size="16" aria-hidden="true" /></span>{{ copy.sources }}</h2></header>
      <p v-if="sourceIssue" class="panel-alert" role="alert">{{ copy[sourceIssue] }}</p>
      <p v-else-if="sourceLoading" class="panel-message" role="status">{{ copy.loading }}</p>
      <p v-else-if="!sources?.length" class="panel-message">{{ copy.noSources }}</p>
      <div v-else class="panel-table-scroll">
        <table class="panel-table stats-source-table" aria-labelledby="channel-stats-title">
          <thead><tr>
            <th scope="col">{{ copy.channel }}</th>
            <th v-for="key in outcomes" :key="key" scope="col">{{ copy[key] }}</th>
            <th scope="col">{{ copy.files }}<small class="source-volume-compact">{{ copy.bytes }}</small></th>
            <th scope="col" class="source-volume">{{ copy.bytes }}</th>
          </tr></thead>
          <tbody><tr v-for="row in sources" :key="row.channel ?? ''" class="stats-source">
            <th scope="row"><span class="stats-source-name">
              <ChannelMark :channel="row.channel" /><bdi>{{ row.channel ? channelName(row.channel, locale) : copy.unknown }}</bdi>
            </span></th>
            <td v-for="key in outcomes" :key="key">{{ numbers.format(row[key]) }}</td>
            <td>{{ numbers.format(row.files) }}<small class="source-volume-compact">{{ formatBytes(row.bytes, locale) }}</small></td>
            <td class="source-volume">{{ formatBytes(row.bytes, locale) }}</td>
          </tr></tbody>
        </table>
      </div>
    </section>
  </main>
</template>

<style scoped>
.stats-heading { flex-wrap: wrap; }
.stats-filters { display: flex; gap: .4rem; flex-wrap: wrap; }
.stats-filters .control { min-inline-size: 7.75rem; }
.stats-metrics { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: .48rem; margin: 0 0 .7rem; }
.stats-metrics div { padding: .63rem .68rem; }
.stats-metrics dt, #channel-stats-title, .stats-source-name { display: flex; align-items: center; gap: .42rem; }
.stats-metrics dt { color: var(--muted); font-size: .74rem; }
.stats-metrics dd { margin: .2rem 0 0; font-size: 1rem; font-weight: 670; font-variant-numeric: tabular-nums; }
.stats-charts { margin-block-end: .7rem; }
.stats-icon { display: grid; place-items: center; flex: none; inline-size: 1.7rem; block-size: 1.7rem; border-radius: 7px; color: var(--accent); background: color-mix(in srgb, currentColor 10%, var(--surface)); }
.stats-icon[data-metric='files'] { color: var(--trend-stored); }
.stats-icon[data-metric='bytes'] { color: light-dark(#6d51ad, #c1a6ff); }
.stats-source { transition: background var(--motion-fast); }
.stats-source:hover { background: var(--field); }
.stats-source-table .source-volume-compact { display: none; }
.filter-mark { --channel-mark-size: 1.36rem; }
@media (max-width: 540px) {
  .stats-source-table :is(th, td) { padding-inline: .38rem; }
  .stats-source-table .source-volume { display: none; }
  .stats-source-table .source-volume-compact { display: block; font-size: .65rem; }
  .stats-source-name { --channel-mark-size: 1.45rem; gap: .25rem; }
}
@media (max-width: 420px) {
  .stats-metrics { gap: .34rem; }
  .stats-metrics div { padding-inline: .48rem; }
  .stats-metrics dd { font-size: .88rem; }
  .stats-metrics dt { align-items: flex-start; flex-direction: column; gap: .22rem; }
}
</style>
