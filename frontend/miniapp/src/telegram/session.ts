import { onUnmounted, ref, shallowRef } from 'vue'
import { defaultBrand, readBrand } from '../appearance/branding'
import { createMiniAppAPI, MiniAppError } from '../downloads/api'
import type { Session } from '../downloads/contracts'

export function useSession(api: ReturnType<typeof createMiniAppAPI> | undefined) {
  const branding = shallowRef(defaultBrand)
  const logo = ref<string>()
  const connected = ref(false)
  const connecting = ref(false)
  const issue = ref<'start' | 'expired' | 'unavailable'>()
  let session: Session | undefined
  let initData: string | undefined
  let disposed = false

  async function connect(proof: string) {
    if (!api || connecting.value) return
    initData = proof
    connecting.value = true
    issue.value = undefined
    try {
      session = await api.session(proof)
      connected.value = true
    } catch (error) {
      const status = error instanceof MiniAppError ? error.status : undefined
      issue.value = status === 403 ? 'start' : status === 401 ? 'expired' : 'unavailable'
    } finally {
      connecting.value = false
    }
    if (session && !disposed) void loadBranding(session.token)
  }

  async function loadBranding(token: string) {
    try {
      const appearance = await api?.appearance(token)
      const next = readBrand(appearance)
      if (next && !disposed) branding.value = next
      if (appearance?.has_logo) {
        const blob = await api?.logo(token)
        if (!disposed && blob) {
          if (logo.value) URL.revokeObjectURL(logo.value)
          logo.value = URL.createObjectURL(blob)
        }
      }
    } catch {
      // The packaged mark is shown until a configured logo can be loaded.
    }
  }

  async function token() {
    if (session && Date.parse(session.expires_at) > Date.now() + 5_000) return session.token
    if (initData && api) {
      try {
        session = await api.session(initData)
        return session.token
      } catch (error) {
        connected.value = false
        issue.value = error instanceof MiniAppError && error.status === 401 ? 'expired' : 'unavailable'
      }
    }
    throw new MiniAppError(401)
  }

  onUnmounted(() => {
    disposed = true
    if (logo.value) URL.revokeObjectURL(logo.value)
  })

  return { branding, logo, connected, connecting, issue, connect, token }
}
