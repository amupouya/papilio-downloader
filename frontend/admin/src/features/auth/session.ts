import { ref, shallowRef } from 'vue'
import { AdminHttpError, requestAdmin } from '../../shared/http/admin'
import type { AdminRequest } from '../../shared/http/admin'
import { readAccount, revokeSession, signIn } from './api'
import type { Account, AuthIssue, Session, SignInInput } from './api'

function loginIssue(error: unknown): AuthIssue {
  if (error instanceof AdminHttpError) {
    if (error.status === 401 || error.status === 403) return 'rejected'
    if (error.status === 422) return 'invalid'
  }
  return 'unavailable'
}

export function useAdminSession() {
  const account = shallowRef<Account>()
  const issue = ref<AuthIssue>()
  const logoutUnconfirmed = ref(false)
  const busy = ref(false)
  let session: Session | undefined

  function clearIssue() {
    issue.value = undefined
    logoutUnconfirmed.value = false
  }

  async function login(input: SignInInput) {
    if (busy.value) return
    clearIssue()
    busy.value = true
    let pendingRefresh: string | undefined
    try {
      const signedIn = await signIn(input)
      pendingRefresh = signedIn.refreshToken
      const profile = await readAccount(signedIn.accessToken)
      session = signedIn
      account.value = profile
    } catch (error) {
      if (pendingRefresh) void revokeSession(pendingRefresh).catch(() => undefined)
      issue.value = loginIssue(error)
    } finally {
      busy.value = false
    }
  }

  async function logout() {
    if (busy.value || !session) return
    busy.value = true
    try {
      await revokeSession(session.refreshToken)
    } catch {
      logoutUnconfirmed.value = true
    } finally {
      session = undefined
      account.value = undefined
      busy.value = false
    }
  }

  const authorizedRequest: AdminRequest = async (path, init) => {
    const active = session
    if (!active) throw new AdminHttpError(401)
    const headers = new Headers(init?.headers)
    headers.set('Authorization', 'Bearer ' + active.accessToken)

    try {
      return await requestAdmin(path, { ...init, headers })
    } catch (error) {
      if (session === active && error instanceof AdminHttpError && error.status === 401) {
        session = undefined
        account.value = undefined
        issue.value = 'expired'
      }
      throw error
    }
  }

  return { account, authorizedRequest, busy, clearIssue, issue, login, logout, logoutUnconfirmed }
}
