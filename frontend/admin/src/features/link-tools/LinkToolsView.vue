<script setup lang="ts">
import { computed, onMounted, useTemplateRef } from 'vue'
import type { Locale } from '../../shared/preferences'
import type { LinkToolsGateway } from './api'
import ChannelCatalog from './ChannelCatalog.vue'
import type { CatalogGateway } from './search'
import LinkInspector from './LinkInspector.vue'
import YoutubeSession from './YoutubeSession.vue'

const props = defineProps<{ locale: Locale; gateway: LinkToolsGateway; catalog: CatalogGateway }>()
const heading = useTemplateRef('heading')
const copy = computed(() => props.locale === 'fa'
  ? { title: 'ابزار لینک', intro: 'لینک‌ها را بررسی کن و نشست منبع دانلود را مدیریت کن.' }
  : { title: 'Link tools', intro: 'Inspect links and manage download-source sessions.' })
onMounted(() => heading.value?.focus())
</script>

<template>
  <main class="panel-page motion-enter" aria-labelledby="tools-title">
    <header class="panel-heading"><div><h1 id="tools-title" ref="heading" tabindex="-1">{{ copy.title }}</h1><p>{{ copy.intro }}</p></div></header>
    <div class="tools-grid"><LinkInspector :locale="locale" :gateway="gateway" /><YoutubeSession :locale="locale" :gateway="gateway" /></div>
    <ChannelCatalog :locale="locale" :gateway="catalog" />
  </main>
</template>

<style scoped>
.tools-grid { display: grid; grid-template-columns: minmax(0, 1.3fr) minmax(0, 1fr); align-items: start; gap: .7rem; margin-block-end: .7rem; }
@media (max-width: 960px) { .tools-grid { grid-template-columns: minmax(0, 1fr); } }
</style>
