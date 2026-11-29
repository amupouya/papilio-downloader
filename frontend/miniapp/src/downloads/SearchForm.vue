<script setup lang="ts">
import { ref } from 'vue'
import { PhArrowDown, PhMagnifyingGlass, PhPinterestLogo, PhSoundcloudLogo, PhYoutubeLogo } from '@phosphor-icons/vue'
import type { MiniAppCopy } from '../ui/copy'
import type { Hit, Source } from './contracts'

defineProps<{ copy: MiniAppCopy; disabled: boolean; busy: boolean; hits?: Hit[]; failed: boolean }>()
const emit = defineEmits<{ search: [source: Source, query: string]; choose: [hit: Hit]; clear: [] }>()
const source = ref<Source>('youtube')
const query = ref('')
const sources = [
  { key: 'youtube', label: 'YouTube', icon: PhYoutubeLogo },
  { key: 'soundcloud', label: 'SoundCloud', icon: PhSoundcloudLogo },
  { key: 'pinterest', label: 'Pinterest', icon: PhPinterestLogo },
] as const

function selectSource(next: Source) {
  if (source.value === next) return
  source.value = next
  emit('clear')
}
</script>

<template>
  <form class="tool-form" @submit.prevent="emit('search', source, query)">
    <div class="tool-title">
      <PhMagnifyingGlass :size="19" weight="bold" aria-hidden="true" />
      <h2>{{ copy.find }}</h2>
    </div>
    <div class="catalogues" :aria-label="copy.search" role="group">
      <button v-for="item in sources" :key="item.key" type="button" :aria-pressed="source === item.key"
        :disabled="busy" @click="selectSource(item.key)">
        <component :is="item.icon" :size="17" weight="fill" aria-hidden="true" />
        {{ item.label }}
      </button>
    </div>
    <div class="search-control">
      <label class="sr-only" for="catalogue-search">{{ copy.search }}</label>
      <input id="catalogue-search" v-model="query" dir="auto" type="search" maxlength="200"
        :placeholder="copy.searchPlaceholder" autocomplete="off">
      <button class="primary" type="submit" :aria-busy="busy" :disabled="disabled || busy || !query.trim()">
        {{ copy.lookup }}
      </button>
    </div>
    <p v-if="failed" role="alert" class="form-hint">{{ copy.searchOffline }}</p>
    <p v-else-if="hits?.length === 0" role="status" class="form-hint">{{ copy.nothing }}</p>
    <ul v-else-if="hits?.length" class="search-results">
      <li v-for="(hit, index) in hits" :key="hit.url + index">
        <button :disabled="disabled" type="button" @click="emit('choose', hit)">
          <span><strong dir="auto">{{ hit.title }}</strong><small v-if="hit.artist" dir="auto">{{ hit.artist }}</small></span>
          <PhArrowDown :size="16" aria-hidden="true" />
        </button>
      </li>
    </ul>
  </form>
</template>
