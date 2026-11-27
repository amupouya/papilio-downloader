<script setup lang="ts">
import { computed, onMounted, ref, shallowRef, watch } from 'vue'
import { PhMagnifyingGlass } from '@phosphor-icons/vue'
import { AdminHttpError } from '../../shared/http/admin'
import type { Locale } from '../../shared/preferences'
import UiButton from '../../shared/ui/UiButton.vue'
import UiSelect from '../../shared/ui/UiSelect.vue'
import UiTextField from '../../shared/ui/UiTextField.vue'
import type { AppearanceGateway } from './contracts'
import type { AppearanceCopy } from './locales'

const props = defineProps<{
  locale: Locale; copy: AppearanceCopy; gateway: AppearanceGateway; disabled: boolean; currentEmoji: string | null
}>()
const emit = defineEmits<{ choose: [value: string | null] }>()

const categories = {
  featured: ['Suggested', 'پیشنهادی'], all: ['All', 'همه'],
  smileys: ['Smileys and emotion', 'صورتک و احساس'], people: ['People and body', 'افراد و بدن'],
  nature: ['Animals and nature', 'حیوانات و طبیعت'], food: ['Food and drink', 'خوراکی و نوشیدنی'],
  travel: ['Travel and places', 'سفر و مکان'], activities: ['Activities', 'فعالیت‌ها'],
  objects: ['Objects', 'اشیا'], symbols: ['Symbols', 'نمادها'],
  flags: ['Flags', 'پرچم‌ها'], components: ['Emoji components', 'اجزای ایموجی'],
} as const
type UnicodeGroup = Exclude<keyof typeof categories, 'all' | 'featured'>
const groups = computed(() => Object.entries(categories).map(([value, names]) => ({
  value, label: names[props.locale === 'fa' ? 1 : 0],
})))
const group = ref('featured')
const query = ref('')
const featured = shallowRef<readonly string[]>([])
const catalogue = shallowRef<Record<UnicodeGroup, string[][]>>()
const loading = ref(false)
const issue = ref<'loadFailed' | 'forbidden'>()
const limit = ref(56)
const needsCatalogue = computed(() => group.value !== 'featured' || Boolean(query.value.trim()))

const choices = computed(() => {
  if (!needsCatalogue.value) return featured.value.map(glyph => ({ glyph, name: glyph }))
  if (!catalogue.value) return []
  const term = query.value.trim().toLowerCase()
  const data = catalogue.value
  const entries = group.value === 'featured' || group.value === 'all' ? Object.values(data).flat() : (
    Object.entries(data).find(([name]) => name === group.value)?.[1] ?? []
  )
  return entries.flatMap(([glyph, name]) =>
    glyph && name && (glyph.includes(term) || name.toLowerCase().includes(term)) ? [{ glyph, name }] : [],
  )
})

async function load() {
  if (loading.value) return
  loading.value = true
  issue.value = undefined
  const loadingCatalogue = needsCatalogue.value
  try {
    if (loadingCatalogue) {
      if (!catalogue.value) catalogue.value = (await import('./unicode-emoji.json')).default
    } else {
      featured.value = await props.gateway.standardEmoji()
    }
  } catch (error) {
    issue.value = error instanceof AdminHttpError && error.status === 403 ? 'forbidden' : 'loadFailed'
  } finally {
    loading.value = false
    if (!loadingCatalogue && needsCatalogue.value && !catalogue.value) void load()
  }
}

watch([group, query], () => {
  limit.value = 56
  if (needsCatalogue.value && !catalogue.value) void load()
  else issue.value = undefined
})

onMounted(load)
</script>

<template>
  <div class="appearance-fields">
    <div class="emoji-filters">
      <UiTextField
        id="appearance-emoji-search" v-model="query" :label="copy.emojiSearch"
        type="text" direction="auto" autocomplete="off" :required="false"
      >
        <template #icon><PhMagnifyingGlass :size="15" /></template>
      </UiTextField>
      <UiSelect v-model="group" :label="copy.emojiGroup" :options="groups" :dir="locale === 'fa' ? 'rtl' : 'ltr'" />
    </div>
    <p v-if="loading" class="appearance-muted" role="status">{{ copy.loading }}</p>
    <p v-else-if="issue" class="appearance-error" role="alert">{{ copy[issue] }}</p>
    <p v-else-if="choices.length === 0" class="appearance-muted">{{ copy.emojiEmpty }}</p>
    <UiButton v-if="issue" variant="secondary" :busy="loading" @click="load">{{ copy.refresh }}</UiButton>
    <div v-if="choices.length" class="emoji-grid" :aria-label="copy.regular" role="group">
      <button
        v-for="{ glyph, name } in choices.slice(0, limit)" :key="glyph" type="button" class="emoji-choice control icon-control"
        :aria-label="glyph" :title="name" :aria-pressed="glyph === currentEmoji" :disabled="disabled"
        @click="emit('choose', glyph)"
      >{{ glyph }}</button>
    </div>
    <div v-if="choices.length > limit || currentEmoji" class="appearance-actions">
      <UiButton v-if="choices.length > limit" variant="secondary" @click="limit += 56">{{ copy.emojiMore }}</UiButton>
      <UiButton v-if="currentEmoji" variant="secondary" :disabled="disabled" @click="emit('choose', null)">{{ copy.noEmoji }}</UiButton>
    </div>
  </div>
</template>
