<script setup lang="ts">
import { computed, ref } from 'vue'
import { PhCaretDown, PhCaretLeft, PhCheck, PhFadersHorizontal, PhGearSix, PhX } from '@phosphor-icons/vue'
import type { Locale } from '../appearance/branding'
import type { MiniAppCopy } from '../ui/copy'
import type { FormatInspection, FormatPreference, OutputFormat } from './contracts'
import { formatLabel } from './formats'
import './format-sheet.css'

const props = defineProps<{
  copy: MiniAppCopy; locale: Locale; connected: boolean; checking: boolean; saving: boolean
  problem: boolean; saved: boolean; inspection?: FormatInspection; preference?: FormatPreference
}>()
const choice = defineModel<OutputFormat | null>({ required: true })
const emit = defineEmits<{ inspect: []; preference: []; save: [format: OutputFormat] }>()
const dialog = ref<HTMLDialogElement>()
const settings = ref(false)
const options = computed<readonly (OutputFormat | null)[]>(() => settings.value
  ? props.preference?.choices ?? []
  : [null, ...(props.inspection?.choices ?? ['original'])])
const groups = computed(() => [
  { label: undefined, options: options.value.filter(item => item === null || item === 'original') },
  { label: props.copy.video, options: options.value.filter(item => item?.startsWith('v')) },
  { label: props.copy.audioList, options: options.value.filter(item => item?.startsWith('a')) },
])

function open() {
  settings.value = false
  dialog.value?.showModal()
  if (props.connected) emit('inspect')
}

function choose(format: OutputFormat | null) {
  if (settings.value) {
    if (format && props.preference?.output_format !== format) emit('save', format)
  } else {
    choice.value = format
    dialog.value?.close()
  }
}

function showPreference() {
  settings.value = true
  emit('preference')
}

</script>

<template>
  <div class="format-control">
    <button class="format-trigger" type="button" aria-haspopup="dialog" :aria-label="copy.formatTitle" @click="open">
      <PhFadersHorizontal :size="17" aria-hidden="true" />
      <bdi>{{ choice ? formatLabel(choice, copy, locale) : copy.formatTitle }}</bdi>
      <PhCaretDown :size="14" aria-hidden="true" />
    </button>

    <dialog ref="dialog" class="format-sheet" aria-labelledby="format-sheet-title"
      @click.self="dialog?.close()">
      <div class="sheet-content">
        <header>
          <button v-if="settings" class="header-control" type="button" :aria-label="copy.back" @click="settings = false">
            <PhCaretLeft class="directional" :size="20" aria-hidden="true" />
          </button>
          <h2 id="format-sheet-title">{{ settings ? copy.defaultFormat : copy.formatTitle }}</h2>
          <button class="header-control" type="button" :aria-label="copy.close" @click="dialog?.close()">
            <PhX :size="20" aria-hidden="true" />
          </button>
        </header>

        <p v-if="settings" class="form-hint">{{ copy.forFuture }}</p>
        <p v-if="settings ? saving : checking" class="form-hint" role="status">
          {{ settings ? copy.starting : copy.checkingFormats }}
        </p>
        <p v-else-if="settings && problem" class="form-hint" role="alert">{{ copy.formatFailed }}</p>
        <p v-else-if="settings && saved" class="form-hint" role="status">{{ copy.savedFormat }}</p>
        <p v-else-if="!settings && inspection?.status === 'unavailable'" class="form-hint">{{ copy.formatUnavailable }}</p>
        <p v-else-if="!settings && inspection?.status === 'undisclosed'" class="form-hint">{{ copy.formatUndisclosed }}</p>

        <div class="sheet-options">
          <template v-for="group in groups" :key="group.label ?? 'original'">
            <section v-if="group.options.length" :aria-label="group.label">
              <h3 v-if="group.label">{{ group.label }}</h3>
              <button v-for="format in group.options" :key="format ?? 'default'" type="button"
                :disabled="settings && saving" :aria-pressed="settings ? preference?.output_format === format : choice === format"
                @click="choose(format)">
                <bdi>{{ formatLabel(format, copy, locale) }}</bdi>
                <PhCheck v-if="(settings ? preference?.output_format : choice) === format" :size="19" weight="bold" aria-hidden="true" />
              </button>
            </section>
          </template>
        </div>
        <button v-if="!settings && connected" class="quiet sheet-preference" type="button" @click="showPreference">
          <PhGearSix :size="18" aria-hidden="true" />{{ copy.defaultFormat }}
        </button>
        <button v-if="settings && problem" class="quiet sheet-preference" type="button" @click="emit('preference')">
          {{ copy.retry }}
        </button>
      </div>
    </dialog>
  </div>
</template>
