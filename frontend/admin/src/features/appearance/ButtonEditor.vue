<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, shallowRef } from 'vue'
import type { Locale } from '../../shared/preferences'
import UiButton from '../../shared/ui/UiButton.vue'
import UiSelect from '../../shared/ui/UiSelect.vue'
import ButtonForm from './ButtonForm.vue'
import { buttonCatalogCopy, buttonTitle } from './button-catalog'
import type { AppearanceGateway, ButtonGroup, ButtonSpec } from './contracts'
import type { AppearanceCopy } from './locales'

const props = defineProps<{ botId: number; gateway: AppearanceGateway; copy: AppearanceCopy; locale: Locale; texts: Readonly<Record<string, string>> }>()
const emit = defineEmits<{ busy: [value: boolean]; dirty: [value: boolean] }>()
const labels = computed(() => buttonCatalogCopy[props.locale])
const specs = shallowRef<readonly ButtonSpec[]>([])
const group = ref<ButtonGroup>('menu')
const selectedKey = ref('search')
const selected = computed(() => specs.value.find(spec => spec.key === selectedKey.value))
const groupOptions = computed(() => [...new Set(specs.value.map(spec => spec.group))].map(value => ({ value, label: labels.value[value] })))
const buttonOptions = computed(() => specs.value.filter(spec => spec.group === group.value)
  .map(spec => ({ value: spec.key, label: buttonTitle(spec.key, props.locale) })))
const dirty = ref(false)
const busy = ref(false)
const loading = ref(false)
const failed = ref(false)
const revision = ref(0)
const controller = new AbortController()
onBeforeUnmount(() => controller.abort())

function setGroup(next: string) {
  const first = specs.value.find(spec => spec.group === next)
  if (first) {
    group.value = first.group
    selectedKey.value = first.key
  }
}

function setDirty(next: boolean) {
  dirty.value = next
  emit('dirty', next)
}

function setBusy(next: boolean) {
  busy.value = next
  emit('busy', next)
}

async function load() {
  loading.value = true
  failed.value = false
  try {
    specs.value = await props.gateway.buttons(props.botId, controller.signal)
    if (!specs.value.length) failed.value = true
  } catch {
    if (!controller.signal.aborted) failed.value = true
  } finally { loading.value = false }
}

onMounted(load)
</script>

<template>
  <p v-if="loading" class="appearance-muted" role="status">{{ copy.loading }}</p>
  <div v-else-if="failed" class="button-picker">
    <p class="appearance-error" role="alert">{{ copy.previewFailed }}</p>
    <UiButton variant="secondary" @click="load">{{ copy.refresh }}</UiButton>
  </div>
  <template v-else-if="selected">
    <div class="button-picker">
      <UiSelect :model-value="group" :label="labels.section" :options="groupOptions" :disabled="dirty || busy"
        :dir="locale === 'fa' ? 'rtl' : 'ltr'" @update:model-value="setGroup" />
      <UiSelect v-model="selectedKey" :label="labels.button" :options="buttonOptions" :disabled="dirty || busy" :dir="locale === 'fa' ? 'rtl' : 'ltr'" />
      <UiButton v-if="dirty" variant="secondary" :disabled="busy" @click="revision++; setDirty(false)">{{ labels.discard }}</UiButton>
    </div>
    <ButtonForm :key="selected.key + ':' + revision" :bot-id="botId" :gateway="gateway" :copy="copy" :locale="locale" :spec="selected"
      :label="texts['button_' + selected.key] ?? buttonTitle(selected.key, locale)"
      @busy="setBusy" @dirty="setDirty" />
  </template>
</template>

<style scoped>
.button-picker { display: flex; flex-wrap: wrap; gap: .45rem; align-items: center; padding: .4rem; border-radius: 7px; background: var(--field); }
</style>
