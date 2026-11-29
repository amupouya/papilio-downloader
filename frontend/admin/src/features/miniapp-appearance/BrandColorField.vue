<script setup lang="ts">
import { computed } from 'vue'
import UiTextField from '../../shared/ui/UiTextField.vue'
import { isColor } from './api'

const props = defineProps<{ id: string; label: string; disabled: boolean; defaultLabel: string }>()
const value = defineModel<string>({ required: true })
const color = computed(() => isColor(value.value) ? value.value : '#6651d6')
</script>

<template>
  <UiTextField :id="id" v-model="value" :label="label" type="text" :required="false" autocomplete="off"
    direction="ltr" :disabled="disabled" :hint="!value ? defaultLabel : undefined">
    <template #trailing>
      <input class="brand-color-swatch" type="color" :value="color" :aria-label="props.label + ' (HEX)'" :data-inherited="!value"
        :disabled="disabled" @input="value = ($event.target as HTMLInputElement).value">
    </template>
  </UiTextField>
</template>
