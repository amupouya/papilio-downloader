import { onUnmounted, ref, shallowRef } from 'vue'
import { MiniAppError, type createMiniAppAPI } from './api'
import type { Delivery, Hit, Membership, OutputFormat, Progress, Source } from './contracts'

function requestId() {
  const random = crypto.getRandomValues(new Uint32Array(2))
  return (random[0]! & 0xfffff) * 0x100000000 + random[1]! + 1
}

export function useRequests(api: ReturnType<typeof createMiniAppAPI> | undefined, token: () => Promise<string>) {
  const busy = ref(false)
  const membership = shallowRef<Membership>()
  const delivery = shallowRef<Delivery>()
  const progress = shallowRef<Progress>()
  const rejected = ref(0)
  const cancelled = ref(false)
  const issue = ref<'requestFailed' | 'unavailable' | 'membershipUnavailable' | 'cancelUnavailable'>()
  let retryKey: { id: number; text: string; format: OutputFormat | null } | undefined
  let tracked: number | undefined
  let timer: number | undefined
  let disposed = false

  async function track(id: number) {
    if (!api || disposed || tracked !== id) return
    let nextPoll: number | undefined
    try {
      const bearer = await token()
      const current = await api.delivery(bearer, id)
      if (!disposed && tracked === id) {
        delivery.value = current
        const ongoing = current.status === 'waiting' || current.status === 'sending'
        if (ongoing) nextPoll = 3_000
        const job = current.job_ids.length === 1 ? current.job_ids[0] : undefined
        if (job !== undefined && current.status === 'waiting') {
          const next = await api.progress(bearer, id, job).catch(() => undefined)
          if (!disposed && tracked === id) progress.value = next
        } else {
          progress.value = undefined
        }
      }
    } catch (error) {
      if (error instanceof MiniAppError && error.status === 401) {
        if (!disposed && tracked === id) issue.value = 'unavailable'
      } else {
        nextPoll = 6_000
      }
    }
    if (!disposed && tracked === id && nextPoll !== undefined) {
      window.clearTimeout(timer)
      timer = window.setTimeout(() => { void track(id) }, nextPoll)
    }
  }

  async function submit(text: string, format: OutputFormat | null) {
    if (!api || busy.value || !text.trim()) return
    busy.value = true
    issue.value = undefined
    if (retryKey?.text !== text || retryKey.format !== format) retryKey = { id: requestId(), text, format }
    try {
      const result = await api.submit(await token(), retryKey.id, text, format)
      membership.value = result.membership ?? undefined
      if (result.id !== null) {
        retryKey = undefined
        window.clearTimeout(timer)
        delivery.value = undefined
        progress.value = undefined
        rejected.value = result.rejected
        cancelled.value = false
        tracked = result.id
        void track(result.id)
      }
      if (result.membership?.unavailable) issue.value = 'membershipUnavailable'
    } catch {
      issue.value = 'requestFailed'
    } finally {
      busy.value = false
    }
  }

  async function checkMembership() {
    if (!api || busy.value) return
    busy.value = true
    issue.value = undefined
    try {
      const current = await api.checkMembership(await token())
      membership.value = current.allowed ? undefined : current
      if (current.allowed && retryKey) {
        busy.value = false
        await submit(retryKey.text, retryKey.format)
      } else if (current.unavailable) {
        issue.value = 'membershipUnavailable'
      }
    } catch {
      issue.value = 'membershipUnavailable'
    } finally {
      busy.value = false
    }
  }

  async function cancel() {
    const id = tracked
    const job = progress.value
    if (!api || id === undefined || job?.status !== 'ready' || cancelled.value || busy.value) return
    busy.value = true
    issue.value = undefined
    window.clearTimeout(timer)
    try {
      await api.cancelJob(await token(), id, job.id)
      if (tracked === id) cancelled.value = true
    } catch {
      issue.value = 'cancelUnavailable'
    } finally {
      busy.value = false
      void track(id)
    }
  }

  onUnmounted(() => {
    disposed = true
    window.clearTimeout(timer)
  })

  return { busy, membership, delivery, progress, rejected, cancelled, issue, submit, checkMembership, cancel }
}

export function useSearch(api: ReturnType<typeof createMiniAppAPI> | undefined, token: () => Promise<string>) {
  const busy = ref(false)
  const hits = shallowRef<Hit[]>()
  const issue = ref(false)

  async function find(source: Source, query: string) {
    if (!api || busy.value || !query.trim()) return
    busy.value = true
    hits.value = undefined
    issue.value = false
    try {
      hits.value = await api.search(await token(), source, query)
    } catch {
      issue.value = true
    } finally {
      busy.value = false
    }
  }

  function clear() {
    hits.value = undefined
    issue.value = false
  }

  return { busy, hits, issue, find, clear }
}
