<script setup lang="ts">
import { useTemplateRef } from 'vue'

defineProps<{
  id: string
  label: string
  type: 'text' | 'tel' | 'password'
  autocomplete: string
  placeholder?: string
  inputmode?: 'numeric' | 'tel'
  error?: string
  disabled?: boolean
  direction?: 'ltr' | 'rtl' | 'auto'
}>()
const value = defineModel<string>({ required: true })
const input = useTemplateRef<HTMLInputElement>('input')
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
        v-model="value"
        :name="id"
        :type="type"
        :autocomplete="autocomplete"
        :placeholder="placeholder"
        :inputmode="inputmode"
        :dir="direction"
        :disabled="disabled"
        :aria-invalid="!!error"
        :aria-describedby="error ? id + '-error' : undefined"
        required
      >
      <slot name="trailing" />
    </div>
    <Transition name="feedback">
      <p v-if="error" :id="id + '-error'" class="field-error">{{ error }}</p>
    </Transition>
  </div>
</template>
