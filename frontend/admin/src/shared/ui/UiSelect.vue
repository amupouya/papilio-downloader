<script setup lang="ts">
import {
  SelectContent, SelectIcon, SelectItem, SelectItemIndicator, SelectItemText,
  SelectPortal, SelectRoot, SelectTrigger, SelectValue, SelectViewport,
} from 'reka-ui'
import { PhCaretDown, PhCheck } from '@phosphor-icons/vue'

defineProps<{
  label: string
  options: readonly { value: string; label: string; lang?: string }[]
}>()
const selected = defineModel<string>({ required: true })
</script>

<template>
  <SelectRoot v-model="selected">
    <SelectTrigger :aria-label="label" class="control select-trigger">
      <slot name="icon" />
      <SelectValue />
      <SelectIcon as-child>
        <PhCaretDown class="select-caret" :size="13" weight="bold" aria-hidden="true" />
      </SelectIcon>
    </SelectTrigger>

    <SelectPortal>
      <SelectContent class="select-popup" position="popper" align="end" :side-offset="7">
        <SelectViewport>
          <SelectItem v-for="item in options" :key="item.value" :value="item.value" class="select-option">
            <SelectItemText><span :lang="item.lang">{{ item.label }}</span></SelectItemText>
            <SelectItemIndicator as-child><PhCheck :size="16" weight="bold" aria-hidden="true" /></SelectItemIndicator>
          </SelectItem>
        </SelectViewport>
      </SelectContent>
    </SelectPortal>
  </SelectRoot>
</template>
