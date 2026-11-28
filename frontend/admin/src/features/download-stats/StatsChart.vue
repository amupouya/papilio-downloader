<script setup lang="ts">
import { computed, ref, useId, useTemplateRef, watch } from 'vue'
import { PhChartLine, PhDatabase } from '@phosphor-icons/vue'
import { formatBytes } from '../../shared/panel/format'
import type { Locale } from '../../shared/preferences'
import { periods } from './api'
import type { StatsPoint, StatsRange } from './api'
import { statsCopy } from './locales'
import { outcomes, timeSlots } from './series'

type TimeSlot = ReturnType<typeof timeSlots>[number]
const plot = { width: 1000, height: 200, inset: 3 }

const props = defineProps<{ locale: Locale; points: readonly StatsPoint[]; range: StatsRange }>()
const copy = computed(() => statsCopy[props.locale])
const slots = computed(() => timeSlots(props.points, props.range))
const metric = ref<'jobs' | 'bytes'>('jobs')
const selected = ref(0)
const chart = useTemplateRef('chart')
const titleId = useId()
const keys = computed(() => metric.value === 'jobs' ? outcomes : ['bytes'] as const)
const title = computed(() => metric.value === 'jobs' ? copy.value.results : copy.value.volume)
const current = computed(() => slots.value[selected.value])
const axis = computed(() => {
  const peak = Math.max(1, ...slots.value.flatMap(slot => keys.value.map(key => slot[key])))
  const intervals = Math.min(4, peak)
  const step = Math.ceil(peak / intervals)
  return { max: step * intervals, ticks: Array.from({ length: intervals + 1 }, (_, i) => i * step) }
})
const lines = computed(() => keys.value.map(key => ({
  key,
  points: slots.value.map((slot, index) => `${x(index) * plot.width},${y(slot[key])}`).join(' '),
})))
const area = computed(() => {
  const line = lines.value[0]
  return line ? `${x(0) * plot.width},${plot.height} ${line.points} ${x(slots.value.length - 1) * plot.width},${plot.height}` : ''
})
const numbers = computed(() => new Intl.NumberFormat(props.locale))
const hourly = computed(() => periods[props.range.period].bucket === 'hour')
const tickDate = computed(() => new Intl.DateTimeFormat(props.locale, hourly.value
  ? { hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }
  : { month: 'short', day: 'numeric', timeZone: 'UTC' }))
const fullDate = computed(() => new Intl.DateTimeFormat(props.locale, hourly.value
  ? { dateStyle: 'medium', timeStyle: 'short' }
  : { dateStyle: 'medium', timeZone: 'UTC' }))
const labelled = computed(() => {
  const end = slots.value.length - 1
  return [...new Set([0, Math.floor(end / 2), end])].map(index => slots.value[index]).filter((slot): slot is TimeSlot => slot !== undefined)
})

watch(slots, values => {
  const lastObserved = values.filter(slot => slot.observed).at(-1)
  selected.value = lastObserved ? values.indexOf(lastObserved) : values.length - 1
}, { immediate: true })

function x(index: number) {
  return (index + .5) / slots.value.length
}

function y(value: number) {
  return plot.height - plot.inset - value / axis.value.max * (plot.height - 2 * plot.inset)
}

function marker(value: number) {
  return { '--point-y': (100 * y(value) / plot.height) + '%', '--point-x': (100 * x(selected.value)) + '%' }
}

function format(value: number) {
  return metric.value === 'bytes' ? formatBytes(value, props.locale) : numbers.value.format(value)
}

function describe(slot: TimeSlot) {
  const values = slot.observed
    ? keys.value.map(key => copy.value[key] + ' ' + format(slot[key])).join(' · ')
    : copy.value.noBucket
  return fullDate.value.format(slot.at) + ' · ' + values
}

function move(event: KeyboardEvent, index: number) {
  const last = slots.value.length - 1
  const next = event.key === 'ArrowLeft' ? index - 1 : event.key === 'ArrowRight' ? index + 1
    : event.key === 'Home' ? 0 : event.key === 'End' ? last : undefined
  if (next === undefined) return
  event.preventDefault()
  selected.value = Math.max(0, Math.min(last, next))
  chart.value?.querySelectorAll<HTMLButtonElement>('.trend-bucket')[selected.value]?.focus()
}
</script>

<template>
  <figure class="panel-card trend" :aria-labelledby="titleId">
    <figcaption class="trend-header">
      <h2 :id="titleId"><span class="trend-icon"><PhChartLine :size="17" aria-hidden="true" /></span>{{ title }}</h2>
      <div class="trend-switch" role="group" :aria-label="copy.metric">
        <button type="button" :aria-pressed="metric === 'jobs'" @click="metric = 'jobs'">
          <PhChartLine :size="14" aria-hidden="true" />{{ copy.countMode }}
        </button>
        <button type="button" :aria-pressed="metric === 'bytes'" @click="metric = 'bytes'">
          <PhDatabase :size="14" aria-hidden="true" />{{ copy.volumeMode }}
        </button>
      </div>
    </figcaption>

    <div class="trend-body">
      <ul class="trend-legend">
        <li v-for="key in keys" :key="key"><i :data-series="key" aria-hidden="true"></i>{{ copy[key] }}</li>
      </ul>
      <div class="trend-grid" dir="ltr">
        <div class="trend-ticks" aria-hidden="true">
          <span v-for="tick in axis.ticks" :key="tick" :style="{ top: (100 * y(tick) / plot.height) + '%' }">{{ format(tick) }}</span>
        </div>
        <div class="trend-plot">
          <i v-for="tick in axis.ticks" :key="tick" class="trend-rule" :style="{ top: (100 * y(tick) / plot.height) + '%' }" aria-hidden="true"></i>
          <svg :key="metric" class="trend-lines" :viewBox="`0 0 ${plot.width} ${plot.height}`" preserveAspectRatio="none" aria-hidden="true">
            <defs>
              <linearGradient :id="`${titleId}-area`" x2="0%" y2="100%">
                <stop offset="0%" stop-color="currentColor" stop-opacity=".2" />
                <stop offset="100%" stop-color="currentColor" stop-opacity="0" />
              </linearGradient>
            </defs>
            <polygon :points="area" :data-series="keys[0]" :fill="`url(#${titleId}-area)`" />
            <polyline v-for="line in lines" :key="line.key" :points="line.points" :data-series="line.key" vector-effect="non-scaling-stroke" />
          </svg>
          <template v-if="current?.observed">
            <i v-for="key in keys" :key="key" class="trend-marker" :data-series="key" :style="marker(current[key])" aria-hidden="true"></i>
          </template>
          <div ref="chart" class="trend-targets">
            <button v-for="(slot, index) in slots" :key="slot.at" type="button" class="trend-bucket"
              :tabindex="selected === index ? 0 : -1" :aria-label="describe(slot)" :aria-pressed="selected === index"
              @mouseenter="selected = index" @focus="selected = index" @click="selected = index" @keydown="move($event, index)"
            ></button>
          </div>
        </div>
        <div class="trend-dates" aria-hidden="true">
          <span v-for="slot in labelled" :key="slot.at">{{ tickDate.format(slot.at) }}</span>
        </div>
      </div>
      <div v-if="current" class="trend-selection" role="status" :aria-label="copy.selected">
        <time :datetime="new Date(current.at).toISOString()">{{ fullDate.format(current.at) }}</time>
        <p v-if="!current.observed">{{ copy.noBucket }}</p>
        <dl v-else>
          <div v-for="key in keys" :key="key"><dt>{{ copy[key] }}</dt><dd>{{ format(current[key]) }}</dd></div>
        </dl>
      </div>
      <details class="trend-data">
        <summary>{{ copy.dataTable }}</summary>
        <div class="panel-table-scroll">
          <table class="panel-table">
            <thead><tr><th scope="col">{{ copy.selected }}</th><th v-for="key in keys" :key="key" scope="col">{{ copy[key] }}</th></tr></thead>
            <tbody><tr v-for="slot in slots" :key="slot.at">
              <th scope="row">{{ fullDate.format(slot.at) }}</th>
              <td v-for="key in keys" :key="key">{{ format(slot[key]) }}</td>
            </tr></tbody>
          </table>
        </div>
      </details>
    </div>
  </figure>
</template>

<style scoped src="./trend.css"></style>
