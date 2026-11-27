import { isolateHistory } from '@codemirror/commands'
import type { EditorView } from '@codemirror/view'

const wrappers = {
  bold: ['**', '**'],
  italic: ['_', '_'],
  strike: ['~~', '~~'],
  code: ['`', '`'],
  link: ['[', '](https://)'],
} as const
const prefixes = { heading: '## ', list: '- ', quote: '> ' } as const
export type EditorAction = keyof typeof wrappers | keyof typeof prefixes

export function applyEditorAction(view: EditorView, action: EditorAction): boolean {
  const { state } = view
  if (state.readOnly) return false
  const { from, to } = state.selection.main
  if (action in wrappers) {
    const [open, close] = wrappers[action as keyof typeof wrappers]
    const insert = open + state.sliceDoc(from, to) + close
    const anchor = action === 'link' ? from + insert.length - 1 - 'https://'.length : from + open.length
    const head = action === 'link' ? from + insert.length - 1 : to + open.length
    view.dispatch({
      changes: { from, to, insert }, selection: { anchor, head },
      userEvent: 'input.format', annotations: isolateHistory.of('full'),
    })
  } else {
    const prefix = prefixes[action as keyof typeof prefixes]
    const first = state.doc.lineAt(from)
    const last = state.doc.lineAt(Math.max(from, to - 1))
    const changes = Array.from({ length: last.number - first.number + 1 }, (_, offset) => ({
      from: state.doc.line(first.number + offset).from, insert: prefix,
    }))
    view.dispatch({ changes, userEvent: 'input.format', annotations: isolateHistory.of('full') })
  }
  view.focus()
  return true
}
