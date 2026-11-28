import { onBeforeUnmount, ref, shallowRef } from 'vue'
import type { Page } from '../http/pages'
import { readIssue } from '../http/pages'

export function usePanelPage<T, Query>(read: (query: Query, page: number, signal: AbortSignal) => Promise<Page<T>>) {
  const result = shallowRef<Page<T>>()
  const page = ref(1)
  const reading = ref(false)
  const issue = ref<'forbidden' | 'unavailable'>()
  let request: AbortController | undefined
  async function load(query: Query, target = 1) {
    request?.abort()
    const active = new AbortController()
    request = active
    reading.value = true
    result.value = undefined
    issue.value = undefined
    try {
      const next = await read(query, target, active.signal)
      if (!active.signal.aborted) {
        result.value = next
        page.value = target
      }
    } catch (error) {
      if (!active.signal.aborted) issue.value = readIssue(error)
    } finally {
      if (request === active) reading.value = false
    }
  }
  onBeforeUnmount(() => request?.abort())
  return { result, page, reading, issue, load }
}
