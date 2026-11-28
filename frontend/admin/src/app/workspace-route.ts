import { onBeforeUnmount, onMounted, shallowRef } from 'vue'
import { isId } from '../shared/http/pages'

export type Section = 'overview' | 'users' | 'downloads' | 'stats' | 'bots'
type WorkspaceRoute = { section: Section; profileId?: number }

function readRoute(hash: string): WorkspaceRoute {
  if (hash === '#/users') return { section: 'users' }
  if (hash === '#/stats') return { section: 'stats' }
  if (hash === '#/bots') return { section: 'bots' }
  if (hash === '#/downloads') return { section: 'downloads' }
  const match = hash.match(/^#\/downloads\/([1-9]\d*)$/)
  const profileId = Number(match?.[1])
  if (match && isId(profileId)) return { section: 'downloads', profileId }
  return { section: 'overview' }
}

export function useWorkspaceRoute() {
  const route = shallowRef(readRoute(window.location.hash))
  function synchronize() { route.value = readRoute(window.location.hash) }
  onMounted(() => window.addEventListener('hashchange', synchronize))
  onBeforeUnmount(() => window.removeEventListener('hashchange', synchronize))
  return route
}
