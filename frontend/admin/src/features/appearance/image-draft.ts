import { computed, ref, shallowRef, watch } from 'vue'
import { AdminHttpError } from '../../shared/http/admin'
import type { AppearanceGateway } from './contracts'

type UploadIssue = 'imageType' | 'imageSize' | 'imageRejected' | 'imageUploadFailed'
const acceptedTypes = ['image/jpeg', 'image/png', 'image/webp']

export function useWelcomeImage(botId: number, gateway: AppearanceGateway) {
  const value = ref('')
  const file = shallowRef<File>()
  const preview = ref<string>()
  const previewFailed = ref(false)
  const issue = ref<UploadIssue>()
  const uploading = ref(false)
  const stored = computed(() => value.value.startsWith('/'))
  const external = computed(() => stored.value ? '' : value.value)
  const reference = computed(() => {
    if (stored.value) return value.value
    try {
      const url = new URL(value.value.trim())
      if (url.protocol === 'https:' && !url.username && !url.password) return url.href
    } catch {
      return undefined
    }
    return undefined
  })
  const invalid = computed(() => !file.value && !!value.value.trim() && !reference.value)

  watch([file, reference], ([draft, path], _, cleanup) => {
    previewFailed.value = false
    if (draft) {
      const url = URL.createObjectURL(draft)
      preview.value = url
      cleanup(() => URL.revokeObjectURL(url))
    } else if (path?.startsWith('/')) {
      preview.value = undefined
      const controller = new AbortController()
      let url: string | undefined
      cleanup(() => {
        controller.abort()
        if (url) URL.revokeObjectURL(url)
      })
      void gateway.imagePreview(botId, path, controller.signal).then(blob => {
        if (!controller.signal.aborted) {
          url = URL.createObjectURL(blob)
          preview.value = url
        }
      }).catch(() => {
        if (!controller.signal.aborted) previewFailed.value = true
      })
    } else {
      preview.value = path
    }
  })

  function reset(next = '') {
    file.value = undefined
    value.value = next
    issue.value = undefined
  }

  function choose(next: File) {
    if (acceptedTypes.includes(next.type)) {
      reset()
      file.value = next
    } else {
      issue.value = 'imageType'
    }
  }

  async function upload() {
    const selected = file.value
    if (!selected) return true
    if (uploading.value) return false
    uploading.value = true
    issue.value = undefined
    try {
      reset(await gateway.uploadImage(botId, selected))
      return true
    } catch (error) {
      const status = error instanceof AdminHttpError ? error.status : undefined
      issue.value = status === 413 ? 'imageSize'
        : status === 400 || status === 415 || status === 422 ? 'imageRejected' : 'imageUploadFailed'
      return false
    } finally {
      uploading.value = false
    }
  }

  return { value, reference, external, stored, file, preview, previewFailed, issue, invalid, uploading, reset, choose, upload }
}
