<script setup lang="ts">
import { computed, onMounted, ref, shallowRef, useTemplateRef, watch } from 'vue'
import { readIssue } from '../../shared/http/pages'
import { channelName, formatBytes } from '../../shared/panel/format'
import type { Locale } from '../../shared/preferences'
import UiButton from '../../shared/ui/UiButton.vue'
import UiSelect from '../../shared/ui/UiSelect.vue'
import { channels, periods, statsRange } from './api'
import type { DownloadStats, DownloadStatsGateway, Period } from './api'
import { statsCopy } from './locales'
import { bySource, outcomes } from './series'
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
const metrics = ['jobs', ...outcomes, 'files', 'bytes'] as const

const heading = useTemplateRef('heading')
const period = ref<Period>('7d')
const source = ref('all')
const revision = ref(0)
const query = computed(() => {
  void revision.value
  return statsRange(period.value, source.value)
})
const stats = shallowRef<DownloadStats>()
const loading = ref(true)
const issue = ref<ReturnType<typeof readIssue>>()
const sourceRows = computed(() => bySource(stats.value?.points ?? []))

watch(query, async (range, _, onCleanup) => {
  const controller = new AbortController()
  onCleanup(() => controller.abort())
  loading.value = true
  issue.value = undefined
  stats.value = undefined
  try {
    const result = await props.gateway.read(range, controller.signal)
    if (!controller.signal.aborted) stats.value = result
  } catch (error) {
    if (!controller.signal.aborted) issue.value = readIssue(error)
  } finally {
    if (!controller.signal.aborted) loading.value = false
  }
}, { immediate: true })

onMounted(() => heading.value?.focus())
</script>

<template>
  <main class="panel-page motion-enter" aria-labelledby="stats-title" :aria-busy="loading">
    <header class="panel-heading stats-heading">
      <div><h1 id="stats-title" ref="heading" tabindex="-1">{{ copy.title }}</h1><p>{{ copy.description }}</p></div>
      <div class="stats-filters">
        <UiSelect v-model="period" :label="copy.range" :options="rangeOptions" :dir="direction" />
        <UiSelect v-model="source" :label="copy.channel" :options="channelOptions" :dir="direction" />
      </div>
    </header>
    <p v-if="loading" role="status" class="panel-message panel-card">{{ copy.loading }}</p>
    <div v-else-if="issue" role="alert" class="panel-alert panel-card">
      {{ copy[issue] }} <UiButton v-if="issue === 'unavailable'" variant="secondary" @click="revision++">{{ copy.retry }}</UiButton>
    </div>
    <template v-else-if="stats">
      <dl class="stats-metrics">
        <div v-for="metric in metrics" :key="metric" class="panel-card">
          <dt>{{ copy[metric] }}</dt>
          <dd>{{ metric === 'bytes' ? formatBytes(stats.totals.bytes, locale) : numbers.format(stats.totals[metric]) }}</dd>
        </div>
      </dl>
      <p v-if="!stats.points.length" class="panel-message panel-card">{{ copy.empty }}</p>
      <template v-else>
        <div class="stats-charts">
          <StatsChart :locale="locale" :points="stats.points" :range="query" metric="jobs" />
          <StatsChart :locale="locale" :points="stats.points" :range="query" metric="bytes" />
        </div>
        <section class="panel-card" aria-labelledby="channel-stats-title">
          <header class="panel-card-header"><h2 id="channel-stats-title">{{ copy.sources }}</h2></header>
          <div class="panel-table-scroll">
            <table class="panel-table" aria-labelledby="channel-stats-title">
              <thead><tr>
                <th scope="col">{{ copy.channel }}</th>
                <th v-for="key in outcomes" :key="key" scope="col">{{ copy[key] }}</th>
                <th scope="col">{{ copy.files }}</th><th scope="col">{{ copy.bytes }}</th>
              </tr></thead>
              <tbody><tr v-for="row in sourceRows" :key="row.channel ?? ''">
                <th scope="row"><bdi>{{ row.channel ? channelName(row.channel, locale) : copy.unknown }}</bdi></th>
                <td v-for="key in outcomes" :key="key">{{ numbers.format(row[key]) }}</td>
                <td>{{ numbers.format(row.files) }}</td><td>{{ formatBytes(row.bytes, locale) }}</td>
              </tr></tbody>
            </table>
          </div>
        </section>
      </template>
    </template>
  </main>
</template>

<style scoped>
.stats-heading { flex-wrap: wrap; }
.stats-filters { display: flex; gap: .4rem; flex-wrap: wrap; }
.stats-filters .control { min-inline-size: 7.75rem; }
.stats-metrics { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: .48rem; margin: 0 0 .7rem; }
.stats-metrics div { padding: .63rem .68rem; }
.stats-metrics dt { color: var(--muted); font-size: .74rem; }
.stats-metrics dd { margin: .2rem 0 0; font-size: 1rem; font-weight: 670; font-variant-numeric: tabular-nums; }
.stats-charts { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: .6rem; margin-block-end: .7rem; }
@media (max-width: 950px) {
  .stats-metrics { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .stats-charts { grid-template-columns: minmax(0, 1fr); }
}
@media (max-width: 420px) {
  .stats-metrics { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
</style>
