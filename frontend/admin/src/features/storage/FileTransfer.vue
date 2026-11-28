<script setup lang="ts">
import { computed, onBeforeUnmount, ref } from 'vue'
import { PhDownloadSimple } from '@phosphor-icons/vue'
import type { Locale } from '../../shared/preferences'
import UiButton from '../../shared/ui/UiButton.vue'
import type { StorageGateway } from './api'

const props = defineProps<{ id: number; name: string; locale: Locale; gateway: StorageGateway }>()
const copy = computed(() => props.locale === 'fa' ? { download: 'دریافت', cancel: 'لغو دریافت', failed: 'دریافت فایل ممکن نشد.' }
  : { download: 'Download', cancel: 'Cancel download', failed: 'Could not download the file.' })
const pending = ref(false)
const failed = ref(false)
let controller: AbortController | undefined
onBeforeUnmount(() => controller?.abort())

async function download() {
  const active = new AbortController()
  controller = active
  pending.value = true
  failed.value = false
  try {
    const response = await props.gateway.download(props.id, active.signal)
    const file = await response.blob()
    const url = URL.createObjectURL(file)
    const anchor = document.createElement('a')
    anchor.href = url
    anchor.download = props.name
    anchor.click()
    setTimeout(() => URL.revokeObjectURL(url), 1000)
  } catch {
    if (!active.signal.aborted) failed.value = true
  } finally {
    pending.value = false
  }
}
</script>

<template>
  <div>
    <UiButton v-if="pending" variant="secondary" @click="controller?.abort()">{{ copy.cancel }}</UiButton>
    <UiButton v-else variant="secondary" @click="download"><template #icon><PhDownloadSimple :size="14" /></template>{{ copy.download }}</UiButton>
    <p v-if="failed" class="field-error" role="alert">{{ copy.failed }}</p>
  </div>
</template>
