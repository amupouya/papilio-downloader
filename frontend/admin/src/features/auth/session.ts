import { ref, shallowRef } from 'vue'
import { AuthError, readAccount, revokeSession, signIn } from './api'
import type { Account, AuthIssue, SignInInput } from './api'

export function useAdminSession() {
  const account = shallowRef<Account>()
  const issue = ref<AuthIssue>()
  const logoutUnconfirmed = ref(false)
  const busy = ref(false)
  let refreshToken: string | undefined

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
      const session = await signIn(input)
      pendingRefresh = session.refreshToken
      const profile = await readAccount(session.accessToken)
      refreshToken = pendingRefresh
      account.value = profile
    } catch (error) {
      if (pendingRefresh) void revokeSession(pendingRefresh).catch(() => undefined)
      issue.value = error instanceof AuthError ? error.issue : 'unavailable'
    } finally {
      busy.value = false
    }
  }

  async function logout() {
    if (busy.value || !refreshToken) return
    busy.value = true
    try {
      await revokeSession(refreshToken)
    } catch {
      logoutUnconfirmed.value = true
    } finally {
      refreshToken = undefined
      account.value = undefined
      busy.value = false
    }
  }

  return { account, busy, clearIssue, issue, login, logout, logoutUnconfirmed }
}
