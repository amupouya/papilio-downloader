<script setup lang="ts">
import { computed } from 'vue'
import { formatBytes } from '../../shared/panel/format'
import type { Locale } from '../../shared/preferences'
import { periods } from './api'
import type { StatsPoint, StatsRange } from './api'
import { statsCopy } from './locales'
import { outcomes, timeSlots } from './series'

const props = defineProps<{ locale: Locale; points: readonly StatsPoint[]; range: StatsRange; metric: 'jobs' | 'bytes' }>()
const copy = computed(() => statsCopy[props.locale])
const slots = computed(() => timeSlots(props.points, props.range))
const keys = computed(() => props.metric === 'jobs' ? outcomes : ['bytes'] as const)
const chartId = computed(() => 'download-chart-' + props.metric)
const max = computed(() => Math.max(1, ...slots.value.map(slot => keys.value.reduce((sum, key) => sum + slot[key], 0))))
const numbers = computed(() => new Intl.NumberFormat(props.locale))
const dates = computed(() => new Intl.DateTimeFormat(props.locale, periods[props.range.period].bucket === 'hour'
  ? { hour: '2-digit', minute: '2-digit' }
  : { month: 'short', day: 'numeric', timeZone: 'UTC' }))
const tooltips = computed(() => new Intl.DateTimeFormat(props.locale, periods[props.range.period].bucket === 'hour'
  ? { dateStyle: 'medium', timeStyle: 'short' }
  : { dateStyle: 'medium', timeZone: 'UTC' }))
</script>

<template>
  <figure class="panel-card download-chart" :aria-labelledby="chartId">
    <figcaption class="panel-card-header"><h2 :id="chartId">{{ metric === 'jobs' ? copy.results : copy.volume }}</h2></figcaption>
    <div class="chart-body">
      <ul class="chart-key" :aria-label="metric === 'jobs' ? copy.results : copy.volume">
        <li v-for="key in keys" :key="key"><i :class="'is-' + key" aria-hidden="true"></i>{{ copy[key] }}</li>
      </ul>
      <div class="chart-plot">
        <span class="axis-max">{{ metric === 'jobs' ? numbers.format(max) : formatBytes(max, locale) }}</span>
        <div class="chart-bars" aria-hidden="true">
          <div v-for="slot in slots" :key="slot.at" class="chart-slot"
            :title="tooltips.format(slot.at) + ' · ' + keys.map(key => copy[key] + ' ' + (key === 'bytes' ? formatBytes(slot.bytes, locale) : numbers.format(slot[key]))).join(' · ')">
            <span v-for="key in keys" :key="key" :class="'is-' + key" :style="{ blockSize: (100 * slot[key] / max) + '%' }"></span>
          </div>
        </div>
        <span class="axis-zero">{{ numbers.format(0) }}</span>
      </div>
      <div class="chart-dates" aria-hidden="true">
        <span v-for="slot in [slots[0], slots[Math.floor(slots.length / 2)], slots[slots.length - 1]]" :key="slot?.at">{{ slot ? dates.format(slot.at) : '' }}</span>
      </div>
      <details class="chart-data">
        <summary>{{ metric === 'jobs' ? copy.results : copy.volume }}</summary>
        <div class="panel-table-scroll">
          <table class="panel-table">
            <thead><tr><th scope="col">{{ copy.range }}</th><th v-for="key in keys" :key="key" scope="col">{{ copy[key] }}</th></tr></thead>
            <tbody><tr v-for="slot in slots" :key="slot.at">
              <th scope="row">{{ tooltips.format(slot.at) }}</th>
              <td v-for="key in keys" :key="key">{{ key === 'bytes' ? formatBytes(slot.bytes, locale) : numbers.format(slot[key]) }}</td>
            </tr></tbody>
          </table>
        </div>
      </details>
    </div>
  </figure>
</template>

<style scoped>
.download-chart { margin: 0; min-inline-size: 0; }
.chart-body { padding: .72rem .78rem; }
.chart-key { display: flex; flex-wrap: wrap; gap: .38rem .72rem; margin: 0 0 .66rem; padding: 0; list-style: none; color: var(--muted); font-size: .73rem; }
.chart-key li { display: flex; align-items: center; gap: .28rem; }
.chart-key i { block-size: .5rem; inline-size: .5rem; border-radius: 2px; }
.chart-plot { display: grid; grid-template-columns: 3.7rem minmax(0, 1fr); grid-template-rows: 1fr auto; column-gap: .35rem; }
.chart-bars { grid-column: 2; grid-row: 1 / 3; display: flex; gap: clamp(1px, .3vw, 4px); block-size: 7rem; border-block: 1px solid var(--line); background: linear-gradient(to bottom, transparent 49%, var(--line) 50%, transparent 51%); }
.chart-slot { flex: 1; min-inline-size: 0; display: flex; flex-direction: column-reverse; }
.chart-slot span { display: block; }
.chart-slot:hover { background-color: var(--hover); }
.is-stored { background: #30998a; }
.is-partial { background: #d6a83d; }
.is-failed { background: #d96367; }
.is-bytes { background: var(--accent); }
.axis-max, .axis-zero { grid-column: 1; line-height: 1.15; color: var(--muted); font-size: .68rem; white-space: nowrap; }
.axis-zero { grid-row: 2; }
.chart-dates { display: flex; justify-content: space-between; gap: .2rem; margin-block-start: .27rem; margin-inline-start: 4.05rem; color: var(--muted); font-size: .68rem; }
.chart-data { font-size: .73rem; margin-block-start: .65rem; color: var(--muted); }
.chart-data summary { cursor: pointer; }
</style>
