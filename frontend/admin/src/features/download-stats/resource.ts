import { computed, ref, shallowRef, watch } from 'vue'
import { readIssue } from '../../shared/http/pages'
import { statsRange } from './api'
import type { DownloadStats, DownloadStatsGateway, Period, SourceStats } from './api'

export function useDownloadStats(gateway: DownloadStatsGateway, selection: () => { period: Period; channel: string }) {
  const revision = ref(0)
  const range = computed(() => {
    void revision.value
    const { period, channel } = selection()
    return statsRange(period, channel)
  })
  const stats = shallowRef<DownloadStats>()
  const loading = ref(true)
  const issue = ref<ReturnType<typeof readIssue>>()
  const sources = shallowRef<SourceStats[]>()
  const sourceLoading = ref(true)
  const sourceIssue = ref<ReturnType<typeof readIssue>>()

  watch(range, async (query, _, onCleanup) => {
    const controller = new AbortController()
    onCleanup(() => controller.abort())
    loading.value = true
    issue.value = undefined
    stats.value = undefined
    sourceLoading.value = true
    sourceIssue.value = undefined
    sources.value = undefined

    const active = () => !controller.signal.aborted
    await Promise.all([
      gateway.read(query, controller.signal).then(
        result => { if (active()) stats.value = result },
        error => { if (active()) issue.value = readIssue(error) },
      ).finally(() => { if (active()) loading.value = false }),
      gateway.readSources(query, controller.signal).then(
        result => { if (active()) sources.value = result },
        error => { if (active()) sourceIssue.value = readIssue(error) },
      ).finally(() => { if (active()) sourceLoading.value = false }),
    ])
  }, { immediate: true })

  return { range, stats, loading, issue, sources, sourceLoading, sourceIssue, refresh: () => { revision.value++ } }
}
