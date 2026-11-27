import { ref, shallowRef } from 'vue'
import { AdminHttpError } from '../../shared/http/admin'

type Issue = 'loadFailed' | 'forbidden' | 'invalid' | 'missingBot' | 'unconfirmed'

export function useAppearanceResource<T>(read: () => Promise<T | null>, write: (input: T) => Promise<T>) {
  const record = shallowRef<T | null>(null)
  const ready = ref(false)
  const loading = ref(false)
  const saving = ref(false)
  const saved = ref(false)
  const needsRead = ref(false)
  const issue = ref<Issue>()

  async function load() {
    if (loading.value || saving.value) return false
    loading.value = true
    issue.value = undefined
    try {
      record.value = await read()
      ready.value = true
      needsRead.value = false
      return true
    } catch (error) {
      issue.value = error instanceof AdminHttpError && error.status === 403 ? 'forbidden' : 'loadFailed'
      return false
    } finally {
      loading.value = false
    }
  }

  async function save(input: T) {
    if (!ready.value || loading.value || saving.value || needsRead.value) return false
    saving.value = true
    saved.value = false
    issue.value = undefined
    try {
      record.value = await write(input)
      saved.value = true
      return true
    } catch (error) {
      const status = error instanceof AdminHttpError ? error.status : undefined
      if (status === 403) issue.value = 'forbidden'
      else if (status === 400 || status === 422) issue.value = 'invalid'
      else if (status === 404) issue.value = 'missingBot'
      else {
        issue.value = 'unconfirmed'
        needsRead.value = true
      }
      return false
    } finally {
      saving.value = false
    }
  }

  return { record, ready, loading, saving, saved, needsRead, issue, load, save }
}
