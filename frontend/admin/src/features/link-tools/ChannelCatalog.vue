<script setup lang="ts">
import { computed, onBeforeUnmount, ref, shallowRef } from 'vue'
import { PhArrowSquareOut, PhMagnifyingGlass } from '@phosphor-icons/vue'
import { readIssue } from '../../shared/http/pages'
import ChannelMark from '../../shared/panel/ChannelMark.vue'
import { channelName } from '../../shared/panel/format'
import type { Locale } from '../../shared/preferences'
import CopyValue from '../../shared/ui/CopyValue.vue'
import UiButton from '../../shared/ui/UiButton.vue'
import UiSelect from '../../shared/ui/UiSelect.vue'
import UiTextField from '../../shared/ui/UiTextField.vue'
import { searchSources } from './search'
import type { CatalogGateway, SearchHit, SearchSource } from './search'

const props = defineProps<{ locale: Locale; gateway: CatalogGateway }>()
const copy = computed(() => props.locale === 'fa' ? {
  title: 'جست‌وجوی چنل‌ها', source: 'چنل', query: 'عبارت جست‌وجو', search: 'جست‌وجو', next: 'نتیجه‌های بیشتر', open: 'نمایش در منبع', link: 'کپی لینک',
  empty: 'نتیجه‌ای پیدا نشد.', forbidden: 'دسترسی جست‌وجوی منبع را نداری.', unavailable: 'جست‌وجو در منبع ممکن نشد.',
} : {
  title: 'Channel search', source: 'Channel', query: 'Search phrase', search: 'Search', next: 'More results', open: 'Open source', link: 'Copy source link',
  empty: 'No results found.', forbidden: 'You do not have access to channel search.', unavailable: 'The source could not complete the search.',
})
const source = ref<SearchSource>('youtube')
const options = computed(() => searchSources.map(value => ({ value, label: channelName(value, props.locale) })))
const phrase = ref('')
const selected = ref<SearchSource>('youtube')
const rows = shallowRef<SearchHit[]>()
const cursor = ref<string | null>(null)
const busy = ref(false)
const issue = ref<ReturnType<typeof readIssue>>()
const controller = new AbortController()

async function search(more = false) {
  const resume = more ? cursor.value : null
  if (!resume) {
    selected.value = source.value
    rows.value = undefined
    cursor.value = null
  }
  busy.value = true
  issue.value = undefined
  try {
    const result = resume
      ? await props.gateway.next(selected.value, resume, controller.signal)
      : await props.gateway.first(selected.value, phrase.value.trim(), controller.signal)
    rows.value = [...(resume ? rows.value ?? [] : []), ...result.rows]
    cursor.value = result.cursor
  } catch (error) {
    if (!controller.signal.aborted) issue.value = readIssue(error)
  } finally { busy.value = false }
}

onBeforeUnmount(() => controller.abort())
</script>

<template>
  <section class="panel-card catalog" aria-labelledby="channel-search">
    <header class="panel-card-header"><h2 id="channel-search"><PhMagnifyingGlass :size="17" aria-hidden="true" /> {{ copy.title }}</h2></header>
    <form class="panel-toolbar catalog-form" @submit.prevent="search()">
      <UiSelect v-model="source" :label="copy.source" :options="options" :disabled="busy" :dir="locale === 'fa' ? 'rtl' : 'ltr'">
        <template #option-prefix="{ value }"><ChannelMark :channel="value" class="catalog-mark" /></template>
      </UiSelect>
      <UiTextField id="channel-phrase" v-model="phrase" :label="copy.query" type="text" autocomplete="off" :disabled="busy" />
      <UiButton type="submit" :busy="busy" :disabled="!phrase.trim()">{{ copy.search }}</UiButton>
    </form>
    <p v-if="issue" role="alert" class="panel-alert">{{ copy[issue] }}</p>
    <p v-else-if="rows && !rows.length" class="panel-message">{{ copy.empty }}</p>
    <ul v-if="rows?.length" class="catalog-results">
      <li v-for="(row, index) in rows" :key="row.id + ':' + index">
        <img v-if="row.thumbnail" class="catalog-thumbnail" :src="row.thumbnail" alt=""
          width="42" height="42" loading="lazy" referrerpolicy="no-referrer" />
        <ChannelMark v-else :channel="selected" />
        <div><strong><bdi>{{ row.title }}</bdi></strong><small v-if="row.artist"><bdi>{{ row.artist }}</bdi></small>
          <CopyValue v-if="row.url" :value="row.url" :label="copy.link" :locale="locale" />
        </div>
        <a v-if="row.url" class="panel-link" :href="row.url" target="_blank" rel="noopener noreferrer">{{ copy.open }} <PhArrowSquareOut :size="14" /></a>
      </li>
    </ul>
    <div v-if="cursor" class="catalog-more"><UiButton variant="secondary" :busy="busy" @click="search(true)">{{ copy.next }}</UiButton></div>
  </section>
</template>

<style scoped>
.catalog-form, .catalog-more { padding: .65rem .8rem; margin: 0; }
.catalog-mark { --channel-mark-size: 1.3rem; }
.catalog-thumbnail { object-fit: cover; border-radius: .45rem; background: var(--field); }
.catalog-results { display: grid; list-style: none; margin: 0; padding: 0 .8rem .4rem; }
.catalog-results li { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; align-items: start; gap: .48rem; padding: .62rem .12rem; border-block-start: 1px solid var(--line); font-size: .84rem; }
.catalog-results small { display: block; color: var(--muted); }
.catalog-results strong { overflow-wrap: anywhere; }
.catalog-results .copy-value { display: flex; font-size: .72rem; }
@media (max-width: 540px) { .catalog-results li .panel-link { grid-column: 2; } }
</style>
