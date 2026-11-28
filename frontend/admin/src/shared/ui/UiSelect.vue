<script setup lang="ts">
import { computed } from 'vue'
import {
  SelectContent, SelectIcon, SelectItem, SelectItemIndicator, SelectItemText,
  SelectPortal, SelectRoot, SelectTrigger, SelectValue, SelectViewport,
} from 'reka-ui'
import { PhCaretDown, PhCheck } from '@phosphor-icons/vue'

const props = defineProps<{
  label: string
  disabled?: boolean
  dir?: 'ltr' | 'rtl'
  options: readonly { value: string; label: string; lang?: string; image?: string }[]
}>()
const selected = defineModel<string>({ required: true })
const current = computed(() => props.options.find(option => option.value === selected.value))
</script>

<template>
  <SelectRoot v-model="selected" :disabled="disabled" :dir="dir">
    <SelectTrigger :aria-label="label" class="control select-trigger">
      <slot v-if="current" name="option-prefix" :value="current.value" />
      <img v-if="current?.image" class="select-thumbnail" :src="current.image" width="22" height="14" alt="" />
      <SelectValue />
      <SelectIcon as-child>
        <PhCaretDown class="select-caret" :size="13" weight="bold" aria-hidden="true" />
      </SelectIcon>
    </SelectTrigger>

    <SelectPortal>
      <SelectContent class="select-popup" position="popper" align="end" :side-offset="7">
        <SelectViewport>
          <SelectItem v-for="item in options" :key="item.value" :value="item.value" class="select-option">
            <span class="select-option-label">
              <slot name="option-prefix" :value="item.value" />
              <img v-if="item.image" class="select-thumbnail" :src="item.image" width="22" height="14" alt="" />
              <SelectItemText><span :lang="item.lang">{{ item.label }}</span></SelectItemText>
            </span>
            <SelectItemIndicator as-child><PhCheck :size="16" weight="bold" aria-hidden="true" /></SelectItemIndicator>
          </SelectItem>
        </SelectViewport>
      </SelectContent>
    </SelectPortal>
  </SelectRoot>
</template>
