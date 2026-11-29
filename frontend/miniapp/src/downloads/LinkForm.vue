<script setup lang="ts">
import { ref } from 'vue'
import { PhArrowDown, PhClipboardText, PhLinkSimple } from '@phosphor-icons/vue'
import type { MiniAppCopy } from '../ui/copy'
import type { OutputFormat } from './contracts'

defineProps<{ copy: MiniAppCopy; disabled: boolean; busy: boolean }>()
const emit = defineEmits<{ submit: [format: OutputFormat | null] }>()
const value = defineModel<string>({ required: true })
const format = ref<OutputFormat | ''>('')
const input = ref<HTMLTextAreaElement>()

async function paste() {
  input.value?.focus()
  try {
    const content = (await navigator.clipboard.readText()).trim()
    if (content) value.value = content.slice(0, 65_536)
  } catch {
    // The focused field also supports the platform's paste action.
  }
}
</script>

<template>
  <form class="tool-form" @submit.prevent="emit('submit', format || null)">
    <div class="tool-title">
      <PhLinkSimple :size="19" weight="bold" aria-hidden="true" />
      <h2>{{ copy.heading }}</h2>
    </div>
    <label class="sr-only" for="download-links">{{ copy.link }}</label>
    <div class="link-control">
      <textarea id="download-links" ref="input" v-model="value" dir="auto" rows="2" maxlength="65536"
        :placeholder="copy.placeholder" spellcheck="false" autocomplete="off" autocapitalize="off"
      />
      <button class="icon-action" type="button" :aria-label="copy.paste" :title="copy.paste" @click="paste">
        <PhClipboardText :size="17" aria-hidden="true" />
      </button>
    </div>
    <div class="form-actions">
      <label class="format-field">
        <span class="sr-only">{{ copy.choose }}</span>
        <select v-model="format">
          <option value="">{{ copy.choose }}</option>
          <option value="original">{{ copy.original }}</option>
          <option value="audio">{{ copy.audio }}</option>
        </select>
      </label>
      <button class="primary" type="submit" :disabled="disabled || busy || !value.trim()" :aria-busy="busy">
        <PhArrowDown :size="17" weight="bold" aria-hidden="true" />{{ copy.submit }}
      </button>
    </div>
    <p class="form-hint">{{ copy.linkHint }}</p>
  </form>
</template>
