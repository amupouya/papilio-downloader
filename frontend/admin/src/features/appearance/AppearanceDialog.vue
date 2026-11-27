<script setup lang="ts">
import { computed, ref, useTemplateRef, watch } from 'vue'
import {
  DialogContent, DialogDescription, DialogOverlay, DialogPortal, DialogRoot, DialogTitle,
  TabsContent, TabsList, TabsRoot, TabsTrigger,
} from 'reka-ui'
import { PhSlidersHorizontal, PhTextAa, PhX } from '@phosphor-icons/vue'
import type { Locale } from '../../shared/preferences'
import ButtonForm from './ButtonForm.vue'
import ContentForm from './ContentForm.vue'
import type { AppearanceGateway } from './contracts'
import { appearanceCopy } from './locales'
import './appearance.css'

const props = defineProps<{ open: boolean; botId: number; botName: string; locale: Locale; gateway: AppearanceGateway }>()
const emit = defineEmits<{ close: []; restoreFocus: [] }>()
const copy = computed(() => appearanceCopy[props.locale])
const heading = useTemplateRef('heading')
const busy = ref(false)
const panel = ref<'messages' | 'button'>('messages')
const openedButtons = ref(false)
watch(panel, value => { if (value === 'button') openedButtons.value = true })

function requestClose(open: boolean) {
  if (!open && !busy.value) emit('close')
}

function focusHeading(event: Event) {
  event.preventDefault()
  heading.value?.focus()
}

function restoreFocus(event: Event) {
  event.preventDefault()
  emit('restoreFocus')
}
</script>

<template>
  <DialogRoot :open="open" @update:open="requestClose">
    <DialogPortal>
      <DialogOverlay class="dialog-overlay" />
      <DialogContent class="dialog-sheet appearance-dialog" @open-auto-focus="focusHeading" @close-auto-focus="restoreFocus">
        <header class="dialog-header">
          <div ref="heading" tabindex="-1" class="appearance-heading">
            <DialogTitle class="dialog-title">{{ copy.title }}</DialogTitle>
            <div class="appearance-bot"><bdi>{{ botName }}</bdi></div>
            <DialogDescription class="dialog-description">{{ copy.description }}</DialogDescription>
          </div>
          <button type="button" class="control icon-control dialog-close" :aria-label="copy.close" :disabled="busy" @click="emit('close')">
            <PhX :size="18" aria-hidden="true" />
          </button>
        </header>
        <TabsRoot v-model="panel" :dir="locale === 'fa' ? 'rtl' : 'ltr'" :unmount-on-hide="false">
          <TabsList class="appearance-tabs" :aria-label="copy.title">
            <TabsTrigger class="appearance-tab" value="messages" :disabled="busy">
              <PhTextAa :size="18" aria-hidden="true" />{{ copy.messages }}
            </TabsTrigger>
            <TabsTrigger class="appearance-tab" value="button" :disabled="busy">
              <PhSlidersHorizontal :size="18" aria-hidden="true" />{{ copy.searchButton }}
            </TabsTrigger>
          </TabsList>
          <TabsContent value="messages" class="appearance-panel">
            <ContentForm :bot-id="botId" :bot-name="botName" :gateway="gateway" :copy="copy" @busy="busy = $event" />
          </TabsContent>
          <TabsContent value="button" class="appearance-panel">
            <ButtonForm v-if="openedButtons" :bot-id="botId" :gateway="gateway" :copy="copy" :locale="locale" @busy="busy = $event" />
          </TabsContent>
        </TabsRoot>
      </DialogContent>
    </DialogPortal>
  </DialogRoot>
</template>
