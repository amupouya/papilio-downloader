import { AdminHttpError, isRecord } from '../../shared/http/admin'
import type { DownloadSubmission } from './api'

export type AdmissionIssue =
  | { kind: 'invalid'; code?: string }
  | { kind: 'forbidden' | 'missingProfile' | 'unconfirmed' }

export function admissionIssue(error: unknown, field: 'url' | 'text'): AdmissionIssue {
  if (error instanceof AdminHttpError) {
    if (error.status === 403) return { kind: 'forbidden' }
    if (error.status === 404) return { kind: 'missingProfile' }
    if (error.status === 400 || error.status === 422) {
      const body = isRecord(error.body) ? error.body : undefined
      const problems = isRecord(body?.error) ? body.error.errors : body?.errors
      const detail = Array.isArray(problems)
        ? problems.find(item => isRecord(item) && Array.isArray(item.loc) && item.loc.includes(field))
        : undefined
      const code = isRecord(detail) && typeof detail.message_code === 'string' ? detail.message_code : undefined
      return { kind: 'invalid', code }
    }
  }
  return { kind: 'unconfirmed' }
}

export function describeSubmissions(text: string, items: readonly DownloadSubmission[]) {
  // The API counts Unicode code points, not JavaScript's UTF-16 units.
  const chars = Array.from(text)
  let index = 0
  let line = 1
  let column = 1
  return items.map(item => {
    while (index < item.offset && index < chars.length) {
      if (chars[index++] === '\n') { line++; column = 1 }
      else column++
    }
    const excerpt = chars.slice(item.offset, item.offset + 105).join('').split(/\s/u, 1)[0] ?? ''
    return { ...item, line, column, excerpt }
  })
}
