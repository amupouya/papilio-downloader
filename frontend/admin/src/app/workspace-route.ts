import { onBeforeUnmount, onMounted, shallowRef } from 'vue'
import { isId } from '../shared/http/pages'

export type Section = 'overview' | 'users' | 'downloads' | 'stats' | 'bots' | 'audit' | 'storage' | 'tools' | 'account' | 'access'
type WorkspaceRoute = { section: Section; profileId?: number; fileId?: number }

function readRoute(hash: string): WorkspaceRoute {
  if (hash === '#/users') return { section: 'users' }
  if (hash === '#/stats') return { section: 'stats' }
  if (hash === '#/bots') return { section: 'bots' }
  if (hash === '#/audit') return { section: 'audit' }
  if (hash === '#/storage') return { section: 'storage' }
  if (hash === '#/tools') return { section: 'tools' }
  if (hash === '#/account') return { section: 'account' }
  if (hash === '#/access') return { section: 'access' }
  if (hash === '#/downloads') return { section: 'downloads' }
  const match = hash.match(/^#\/downloads\/([1-9]\d*)$/)
  const profileId = Number(match?.[1])
  if (match && isId(profileId)) return { section: 'downloads', profileId }
  const file = hash.match(/^#\/storage\/([1-9]\d*)$/)
  const fileId = Number(file?.[1])
  if (file && isId(fileId)) return { section: 'storage', fileId }
  return { section: 'overview' }
}

export function useWorkspaceRoute() {
  const route = shallowRef(readRoute(window.location.hash))
  function synchronize() { route.value = readRoute(window.location.hash) }
  onMounted(() => window.addEventListener('hashchange', synchronize))
  onBeforeUnmount(() => window.removeEventListener('hashchange', synchronize))
  return route
}
