<script setup lang="ts">
import { PhCaretDown, PhCheck } from '@phosphor-icons/vue'
import { ref, useId, watch } from 'vue'
import { languages, type Locale } from './locales'

defineProps<{ locale: Locale; label: string }>()
const emit = defineEmits<{ change: [Locale] }>()

const menuId = useId()
const picker = ref<HTMLElement>()
const trigger = ref<HTMLButtonElement>()
const open = ref(false)

watch(open, (visible, _, cleanup) => {
  if (!visible) return
  const closeOutside = (event: PointerEvent) => {
    if (event.target instanceof Node && !picker.value?.contains(event.target)) open.value = false
  }
  document.addEventListener('pointerdown', closeOutside)
  cleanup(() => document.removeEventListener('pointerdown', closeOutside))
})

function close() {
  open.value = false
  trigger.value?.focus({ preventScroll: true })
}

function handleEscape(event: KeyboardEvent) {
  if (!open.value) return
  event.stopPropagation()
  close()
}

function leave(event: FocusEvent) {
  if (event.relatedTarget instanceof Node && !picker.value?.contains(event.relatedTarget)) open.value = false
}

function choose(locale: Locale) {
  emit('change', locale)
  close()
}
</script>

<template>
  <div ref="picker" class="language-picker" @keydown.esc="handleEscape" @focusout="leave">
    <button ref="trigger" type="button" class="header-control language-trigger" :aria-label="label"
      :aria-expanded="open" :aria-controls="menuId" @click="open = !open">
      <img :src="languages[locale].flag" class="flag" width="20" height="14" alt="">
      <PhCaretDown class="caret" :size="10" weight="bold" aria-hidden="true" />
    </button>
    <Transition name="language-menu">
      <div v-show="open" :id="menuId" class="language-menu" role="group" :aria-label="label">
        <p aria-hidden="true">{{ label }}</p>
        <button v-for="(language, code) in languages" :key="code" type="button" class="language-option"
          :aria-pressed="code === locale" @click="choose(code)">
          <img :src="language.flag" class="flag" width="20" height="14" alt="">
          <bdi :lang="code">{{ language.label }}</bdi>
          <PhCheck v-if="code === locale" :size="14" weight="bold" aria-hidden="true" />
        </button>
      </div>
    </Transition>
  </div>
</template>

<style scoped>
.language-picker { position: relative; }
.language-trigger { display: flex; justify-content: center; gap: .32rem; }
.language-trigger[aria-expanded='true'] { background: var(--tint); }
.caret { transition: rotate .15s ease-out; }
.language-trigger[aria-expanded='true'] .caret { rotate: 180deg; }
.flag { flex: none; display: block; border-radius: .18rem; box-shadow: 0 0 0 1px var(--line); }
.language-menu {
  position: absolute;
  inset-block-start: calc(100% + .38rem);
  inset-inline-end: 0;
  display: grid;
  gap: .12rem;
  inline-size: 10.4rem;
  max-block-size: calc(var(--page-height) - var(--safe-top) - var(--safe-bottom) - 5rem);
  overflow-y: auto;
  overscroll-behavior: contain;
  padding: .3rem;
  border: 1px solid var(--line);
  border-radius: .8rem;
  background: var(--raised);
  box-shadow: 0 .45rem 1.45rem #0004;
}
.language-menu p { padding: .25rem .45rem .16rem; color: var(--muted); font-size: .72rem; font-weight: 650; }
.language-option {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) .9rem;
  align-items: center;
  gap: .52rem;
  min-block-size: 2.55rem;
  padding: .25rem .45rem;
  border: 0;
  border-radius: .45rem;
  background: transparent;
  font-size: .84rem;
  text-align: start;
}
.language-option bdi { justify-self: start; }
.language-option[aria-pressed='true'] { background: var(--tint); font-weight: 650; }
.language-option:focus-visible { outline-offset: -2px; }
@media (hover: hover) {
  .language-option:hover { background: var(--tint); }
}
.language-menu-enter-active, .language-menu-leave-active { transition: opacity .15s ease-out, translate .15s ease-out; }
.language-menu-enter-from, .language-menu-leave-to { opacity: 0; translate: 0 -.2rem; }
</style>
