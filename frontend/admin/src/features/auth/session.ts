import { ref, shallowRef } from 'vue'
import { AdminHttpError, requestAdmin, requestAdminPreview, requestAdminTransfer } from '../../shared/http/admin'
import type { AdminTransport } from '../../shared/http/admin'
import { readAccount, revokeSession, rotateSession, signIn } from './api'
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
  let rotating: Promise<Session | undefined> | undefined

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
      if (rotating) await rotating
      if (session) await revokeSession(session.refreshToken)
    } catch {
      logoutUnconfirmed.value = true
    } finally {
      clearSession()
      busy.value = false
    }
  }

  function clearSession() {
    session = undefined
    account.value = undefined
  }

  function recover(active: Session) {
    if (session !== active || busy.value) return Promise.resolve(session)
    if (!rotating) {
      rotating = rotateSession(active.refreshToken).then(next => {
        if (session === active) session = next
        return session === next ? next : undefined
      }).catch(error => {
        if (session === active) {
          clearSession()
          issue.value = 'expired'
        }
        throw error
      }).finally(() => { rotating = undefined })
    }
    return rotating
  }

  function authorize<T>(transport: AdminTransport<T>): AdminTransport<T> {
    return async (path, init) => {
      const active = session
      if (!active) throw new AdminHttpError(401)
      const headers = new Headers(init?.headers)
      const send = (credential: Session) => {
        headers.set('Authorization', 'Bearer ' + credential.accessToken)
        return transport(path, { ...init, headers })
      }

      try {
        return await send(active)
      } catch (error) {
        if (error instanceof AdminHttpError && error.status === 401 && error.code !== 'invalid_credentials') {
          if (error.code === 'token_expired') {
            const next = await recover(active)
            if (next && next !== active && session === next) {
              init?.signal?.throwIfAborted()
              return send(next)
            }
          }
          if (session === active && !busy.value) {
            clearSession()
            issue.value = 'expired'
          }
        }
        throw error
      }
    }
  }

  const authorizedRequest = authorize(requestAdmin)
  const authorizedPreview = authorize(requestAdminPreview)
  const authorizedTransfer = authorize(requestAdminTransfer)

  return { account, authorizedRequest, authorizedPreview, authorizedTransfer, busy, clearIssue, clearSession, issue, login, logout, logoutUnconfirmed }
}
