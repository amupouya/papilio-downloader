import { ref, watchEffect } from 'vue'
import type { Ref } from 'vue'

export function useObjectImage(image: Readonly<Ref<Blob | undefined>>) {
  const url = ref<string>()
  watchEffect(cleanup => {
    const current = image.value
    const objectURL = current ? URL.createObjectURL(current) : undefined
    url.value = objectURL
    if (objectURL) cleanup(() => URL.revokeObjectURL(objectURL))
  })
  return url
}
