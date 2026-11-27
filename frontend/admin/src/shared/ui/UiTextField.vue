<script setup lang="ts">
import { computed, useTemplateRef } from 'vue'
import { localizeDigits } from '../locale/digits'
import type { Locale } from '../preferences'

const props = defineProps<{
  id: string
  label: string
  type: 'text' | 'tel' | 'password' | 'url'
  autocomplete: string
  inputmode?: 'numeric' | 'tel'
  error?: string
  hint?: string
  disabled?: boolean
  direction?: 'ltr' | 'rtl' | 'auto'
  digitLocale?: Locale
  required?: boolean
}>()
const value = defineModel<string>({ required: true })
const input = useTemplateRef<HTMLInputElement>('input')
const describedBy = computed(() => [
  props.hint && props.id + '-hint',
  props.error && props.id + '-error',
].filter(Boolean).join(' ') || undefined)

const displayed = computed({
  get: () => props.digitLocale ? localizeDigits(value.value, props.digitLocale) : value.value,
  set: (entered: string) => {
    const next = props.digitLocale ? localizeDigits(entered, props.digitLocale) : entered
    const field = input.value
    if (field && field.value !== next) {
      // Replacing a digit keeps its length, so editing in the middle keeps the caret.
      const { selectionStart, selectionEnd, selectionDirection } = field
      field.value = next
      if (selectionStart !== null && selectionEnd !== null) {
        field.setSelectionRange(selectionStart, selectionEnd, selectionDirection ?? undefined)
      }
    }
    value.value = next
  },
})

defineExpose({ focus: () => input.value?.focus() })
</script>

<template>
  <div class="field">
    <label :for="id">{{ label }}</label>
    <div class="control field-control" :data-invalid="!!error">
      <span v-if="$slots.icon" class="field-icon" aria-hidden="true"><slot name="icon" /></span>
      <input
        :id="id"
        ref="input"
        v-model="displayed"
        :name="id"
        :type="type"
        :autocomplete="autocomplete"
        :inputmode="inputmode"
        :dir="direction"
        :data-digit-locale="digitLocale"
        :disabled="disabled"
        :aria-invalid="!!error"
        :aria-describedby="describedBy"
        :required="required ?? true"
      >
      <slot name="trailing" />
    </div>
    <p v-if="hint" :id="id + '-hint'" class="field-hint">{{ hint }}</p>
    <Transition name="feedback">
      <p v-if="error" :id="id + '-error'" class="field-error">{{ error }}</p>
    </Transition>
  </div>
</template>
