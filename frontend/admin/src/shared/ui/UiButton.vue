<script setup lang="ts">
import { useTemplateRef } from 'vue'

defineProps<{
  type?: 'button' | 'submit'
  busy?: boolean
  disabled?: boolean
  variant?: 'primary' | 'secondary'
}>()
const button = useTemplateRef<HTMLButtonElement>('button')
defineExpose({ focus: () => button.value?.focus() })
</script>

<template>
  <button ref="button" class="ui-button" :class="variant === 'secondary' ? 'control secondary' : 'primary'" :type="type ?? 'button'" :disabled="busy || disabled">
    <span v-if="busy" class="button-spinner" aria-hidden="true"></span>
    <slot v-else name="icon" />
    <span><slot /></span>
  </button>
</template>
