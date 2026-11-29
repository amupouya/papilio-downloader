<script setup lang="ts">
import { ref } from 'vue'
import { PhArrowDown, PhMagnifyingGlass } from '@phosphor-icons/vue'
import type { MiniAppCopy } from '../ui/copy'
import type { Hit, Source } from './contracts'
import SearchSources from './SearchSources.vue'

defineProps<{ copy: MiniAppCopy; disabled: boolean; busy: boolean; hits?: Hit[]; failed: boolean }>()
const emit = defineEmits<{ search: [source: Source, query: string]; choose: [hit: Hit]; clear: [] }>()
const source = defineModel<Source>({ required: true })
const query = ref('')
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
    <SearchSources :label="copy.search" :selection="source" :disabled="busy" @select="selectSource" />
    <div class="search-control">
      <label class="sr-only" for="catalogue-search">{{ copy.search }}</label>
      <input id="catalogue-search" v-model="query" dir="auto" type="search" maxlength="200"
        :placeholder="copy.searchPlaceholder" autocomplete="off" enterkeyhint="search">
      <button class="primary" type="submit" :aria-busy="busy" :disabled="disabled || busy || !query.trim()">
        <PhMagnifyingGlass :size="18" weight="bold" aria-hidden="true" />
        <span class="sr-only">{{ copy.lookup }}</span>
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
