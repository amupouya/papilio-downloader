<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, shallowRef } from 'vue'
import { readIssue } from '../../shared/http/pages'
import ChannelMark from '../../shared/panel/ChannelMark.vue'
import { channelName, formatBytes } from '../../shared/panel/format'
import type { Locale } from '../../shared/preferences'
import UiButton from '../../shared/ui/UiButton.vue'
import type { ChannelStat, UsersGateway } from './api'

const props = defineProps<{ id: number; name: string; locale: Locale; gateway: UsersGateway }>()
const emit = defineEmits<{ close: [] }>()
const copy = computed(() => props.locale === 'fa'
  ? { title: 'مصرف تأییدشده', close: 'بستن', count: 'تعداد', bytes: 'حجم', empty: 'تحویل تأییدشده‌ای ثبت نشده.', loading: 'در حال دریافت…', forbidden: 'دسترسی گزارش مصرف را نداری.', unavailable: 'دریافت گزارش ممکن نشد.' }
  : { title: 'Confirmed usage', close: 'Close', count: 'Count', bytes: 'Volume', empty: 'No confirmed deliveries.', loading: 'Loading…', forbidden: 'You do not have access to this report.', unavailable: 'Could not retrieve usage.' })
const numbers = computed(() => new Intl.NumberFormat(props.locale))
const total = shallowRef<Awaited<ReturnType<UsersGateway['profileTotals']>>>()
const sources = shallowRef<ChannelStat[]>()
const totalIssue = ref<ReturnType<typeof readIssue>>()
const sourceIssue = ref<ReturnType<typeof readIssue>>()
const controller = new AbortController()

onMounted(async () => {
  const [totals, bySource] = await Promise.allSettled([
    props.gateway.profileTotals(props.id, controller.signal), props.gateway.profileStats(props.id, controller.signal),
  ])
  if (controller.signal.aborted) return
  if (totals.status === 'fulfilled') total.value = totals.value
  else totalIssue.value = readIssue(totals.reason)
  if (bySource.status === 'fulfilled') sources.value = bySource.value
  else sourceIssue.value = readIssue(bySource.reason)
})
onBeforeUnmount(() => controller.abort())
</script>

<template>
  <section class="panel-card user-usage motion-enter" aria-labelledby="profile-usage">
    <header class="panel-card-header"><h2 id="profile-usage">{{ copy.title }} · <bdi>{{ name }}</bdi></h2>
      <UiButton variant="secondary" @click="emit('close')">{{ copy.close }}</UiButton>
    </header>
    <p v-if="totalIssue" class="panel-alert" role="alert">{{ copy[totalIssue] }}</p>
    <p v-if="total" class="panel-message">{{ copy.count }} <bdi>{{ numbers.format(total.count) }}</bdi> · {{ copy.bytes }} <bdi>{{ formatBytes(total.bytes, locale) }}</bdi></p>
    <p v-if="sourceIssue" class="panel-alert" role="alert">{{ copy[sourceIssue] }}</p>
    <p v-else-if="!sources" class="panel-message" role="status">{{ copy.loading }}</p>
    <p v-else-if="!sources.length" class="panel-message">{{ copy.empty }}</p>
    <ul v-else class="profile-sources">
      <li v-for="row in sources" :key="row.channel"><ChannelMark :channel="row.channel" /> <bdi>{{ channelName(row.channel, locale) }}</bdi>
        <bdi>{{ numbers.format(row.count) }}</bdi><bdi>{{ formatBytes(row.bytes, locale) }}</bdi>
      </li>
    </ul>
  </section>
</template>

<style scoped>
.user-usage { margin-block-start: .65rem; }
.profile-sources { list-style: none; margin: 0; padding: .5rem .8rem; }
.profile-sources li { display: flex; align-items: center; flex-wrap: wrap; gap: .4rem; padding: .25rem 0; font-size: .8rem; }
</style>
