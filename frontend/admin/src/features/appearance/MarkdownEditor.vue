<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, shallowRef, useTemplateRef, watch } from 'vue'
import { defaultKeymap, history, historyKeymap, redo, redoDepth, undo, undoDepth } from '@codemirror/commands'
import { markdown } from '@codemirror/lang-markdown'
import { defaultHighlightStyle, syntaxHighlighting } from '@codemirror/language'
import { Compartment, EditorState, Transaction } from '@codemirror/state'
import { EditorView, keymap } from '@codemirror/view'
import {
  PhArrowCounterClockwise, PhArrowClockwise, PhCode, PhLinkSimple, PhListBullets,
  PhQuotes, PhTextB, PhTextH, PhTextItalic, PhTextStrikethrough,
} from '@phosphor-icons/vue'
import type { Locale } from '../../shared/preferences'
import UiSelect from '../../shared/ui/UiSelect.vue'
import { applyEditorAction } from './editor-actions'
import type { EditorAction } from './editor-actions'
import type { AppearanceCopy } from './locales'
import { sourceLength } from './message-draft'
import type { MessageFormat } from './message-draft'

const props = defineProps<{
  id: string; label: string; copy: AppearanceCopy; locale: Locale; limit: number; disabled: boolean; error?: string
}>()
const value = defineModel<string>({ required: true })
const format = defineModel<MessageFormat>('format', { required: true })
const formatControl = computed({
  get: (): string => format.value,
  set: (next: string) => { if (next === 'plain' || next === 'markdown') format.value = next },
})
const field = useTemplateRef('field')
const state = shallowRef<EditorState>()
const syntax = new Compartment()
const access = new Compartment()
let view: EditorView | undefined
const length = computed(() => sourceLength(value.value))
const numbers = computed(() => new Intl.NumberFormat(props.locale))
const formats = computed(() => [
  { value: 'markdown', label: 'Markdown', lang: 'en' }, { value: 'plain', label: props.copy.plainText },
])
const actions = [
  ['bold', PhTextB], ['italic', PhTextItalic], ['strike', PhTextStrikethrough], ['heading', PhTextH],
  ['list', PhListBullets], ['quote', PhQuotes], ['code', PhCode], ['link', PhLinkSimple],
] as const

function permissions() {
  return [
    EditorState.readOnly.of(props.disabled),
    EditorView.editable.of(!props.disabled),
    EditorView.contentAttributes.of({
      'aria-labelledby': props.id + '-label', 'aria-describedby': props.id + '-status',
      'aria-invalid': String(!!props.error), 'aria-multiline': 'true',
      'spellcheck': 'true',
    }),
  ]
}

function action(kind: EditorAction) {
  return view && format.value === 'markdown' ? applyEditorAction(view, kind) : false
}

function historyAction(kind: 'undo' | 'redo') {
  if (view) {
    (kind === 'undo' ? undo : redo)(view)
    view.focus()
  }
}

onMounted(() => {
  if (!field.value) return
  view = new EditorView({
    parent: field.value,
    doc: value.value,
    extensions: [
      EditorView.lineWrapping,
      EditorView.perLineTextDirection.of(true),
      history(),
      syntax.of(format.value === 'markdown' ? markdown() : []),
      access.of(permissions()),
      syntaxHighlighting(defaultHighlightStyle),
      keymap.of([
        { key: 'Mod-b', run: () => action('bold') },
        { key: 'Mod-i', run: () => action('italic') },
        ...defaultKeymap, ...historyKeymap,
      ]),
      EditorView.updateListener.of(update => {
        state.value = update.state
        if (update.docChanged) value.value = update.state.doc.toString()
      }),
    ],
  })
  state.value = view.state
})

watch(value, next => {
  if (view && view.state.doc.toString() !== next) {
    view.dispatch({
      changes: { from: 0, to: view.state.doc.length, insert: next },
      annotations: Transaction.addToHistory.of(false),
    })
  }
})
watch(format, next => view?.dispatch({ effects: syntax.reconfigure(next === 'markdown' ? markdown() : []) }))
watch([() => props.disabled, () => props.error], () => view?.dispatch({ effects: access.reconfigure(permissions()) }))
onBeforeUnmount(() => view?.destroy())
</script>

<template>
  <section class="message-editor" :class="{ 'is-invalid': error }">
    <header class="message-editor-header">
      <h3 :id="id + '-label'">{{ label }}</h3>
      <UiSelect v-model="formatControl" :options="formats" :label="copy.textFormat" :disabled="disabled" />
    </header>
    <div class="editor-tools" :aria-label="copy.formatTools" role="group">
      <button
        v-for="[kind, icon] in actions" :key="kind" type="button" class="editor-tool"
        :title="copy.editorActions[kind]" :aria-label="copy.editorActions[kind]"
        :disabled="disabled || format !== 'markdown'" @click="action(kind)"
      ><component :is="icon" :size="17" aria-hidden="true" /></button>
      <div class="editor-history">
        <button type="button" class="editor-tool" :title="copy.undo" :aria-label="copy.undo"
          :disabled="disabled || !state || undoDepth(state) === 0" @click="historyAction('undo')"
        ><PhArrowCounterClockwise :size="17" aria-hidden="true" /></button>
        <button type="button" class="editor-tool" :title="copy.redo" :aria-label="copy.redo"
          :disabled="disabled || !state || redoDepth(state) === 0" @click="historyAction('redo')"
        ><PhArrowClockwise :size="17" aria-hidden="true" /></button>
      </div>
    </div>
    <div ref="field" class="editor-source"></div>
    <footer :id="id + '-status'" class="editor-footer">
      <span v-if="error" role="alert">{{ error }}</span>
      <span v-else>{{ format === 'markdown' ? copy.markdownHint : copy.plainHint }}</span>
      <bdi>{{ numbers.format(length) }} / {{ numbers.format(limit) }}</bdi>
    </footer>
  </section>
</template>
