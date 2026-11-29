import { ref, shallowRef, watch, type Ref } from 'vue'
import type { Locale } from '../appearance/branding'
import type { MiniAppCopy } from '../ui/copy'
import type { createMiniAppAPI } from './api'
import type { FormatInspection, FormatPreference, OutputFormat } from './contracts'

export function formatLabel(format: OutputFormat | null, copy: MiniAppCopy, locale: Locale): string {
  if (format === null) return copy.defaultChoice
  if (format === 'original') return copy.original
  if (format === 'audio') return copy.audio
  const value = new Intl.NumberFormat(locale, { useGrouping: false }).format(Number(format.slice(1)))
  return format.startsWith('v') ? value + 'p' : `MP3 · ${value} ${copy.bitrate}`
}

export function useFormats(
  api: ReturnType<typeof createMiniAppAPI> | undefined,
  token: () => Promise<string>,
  text: Ref<string>,
) {
  const choice = ref<OutputFormat | null>(null)
  const inspection = shallowRef<FormatInspection>()
  const preference = shallowRef<FormatPreference>()
  const checking = ref(false)
  const saving = ref(false)
  const problem = ref(false)
  const saved = ref(false)
  let inspectedText: string | undefined

  watch(text, () => {
    choice.value = null
    inspection.value = undefined
    inspectedText = undefined
  })

  async function inspect() {
    const value = text.value.trim()
    if (!api || !value || checking.value || inspectedText === value) return
    checking.value = true
    try {
      const available = await api.inspectFormats(await token(), value)
      if (text.value.trim() === value) {
        inspection.value = available
        if (available.status !== 'unavailable') inspectedText = value
      }
    } catch {
      if (text.value.trim() === value) {
        inspection.value = { choices: ['original'], resolutions: [], status: 'unavailable' }
      }
    } finally {
      checking.value = false
    }
  }

  async function loadPreference() {
    if (!api || saving.value) return
    problem.value = false
    saved.value = false
    saving.value = true
    try {
      preference.value = await api.formatPreference(await token())
    } catch {
      problem.value = true
    } finally {
      saving.value = false
    }
  }

  async function savePreference(format: OutputFormat) {
    if (!api || saving.value) return
    problem.value = false
    saved.value = false
    saving.value = true
    try {
      preference.value = await api.saveFormatPreference(await token(), format)
      saved.value = true
    } catch {
      problem.value = true
    } finally {
      saving.value = false
    }
  }

  return { choice, inspection, preference, checking, saving, problem, saved, inspect, loadPreference, savePreference }
}
