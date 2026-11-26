<script setup lang="ts">
defineProps<{
  type?: 'button' | 'submit'
  busy?: boolean
  disabled?: boolean
  variant?: 'primary' | 'secondary'
}>()
</script>

<template>
  <button class="ui-button" :class="variant === 'secondary' ? 'control secondary' : 'primary'" :type="type ?? 'button'" :disabled="busy || disabled">
    <span v-if="busy" class="button-spinner" aria-hidden="true"></span>
    <slot v-else name="icon" />
    <span><slot /></span>
  </button>
</template>
