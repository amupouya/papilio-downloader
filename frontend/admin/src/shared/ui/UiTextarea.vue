<script setup lang="ts">
const props = defineProps<{
  id: string
  label: string
  disabled?: boolean
  error?: string
}>()
const value = defineModel<string>({ required: true })
</script>

<template>
  <div class="field">
    <label :for="id">{{ label }}</label>
    <div class="control field-control textarea-control" :data-invalid="!!error">
      <textarea
        :id="id" v-model="value" rows="3" dir="auto" :disabled="disabled"
        :aria-invalid="!!error" :aria-describedby="error ? props.id + '-error' : undefined"
      ></textarea>
    </div>
    <Transition name="feedback">
      <p v-if="error" :id="id + '-error'" class="field-error">{{ error }}</p>
    </Transition>
  </div>
</template>
