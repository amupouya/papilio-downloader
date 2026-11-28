import { AdminHttpError, isRecord } from './admin'
import type { AdminResponse } from './admin'

export function isCount(value: unknown): value is number {
  return typeof value === 'number' && Number.isSafeInteger(value) && value >= 0
}

export function isId(value: unknown): value is number {
  return isCount(value) && value > 0
}

export function isDate(value: unknown): value is string {
  return typeof value === 'string' && Number.isFinite(Date.parse(value))
}

export function readRows<T>(data: unknown, parse: (row: unknown) => T): T[] {
  if (!Array.isArray(data)) throw new AdminHttpError(502)
  return data.map(parse)
}

export type Page<T> = { rows: readonly T[]; total: number; pages: number; previous: boolean; next: boolean }

export function readPage<T>({ data, meta }: AdminResponse, parse: (row: unknown) => T): Page<T> {
  if (!isRecord(meta) || !isCount(meta.total_items) || !isCount(meta.total_pages)
    || typeof meta.has_prev !== 'boolean' || typeof meta.has_next !== 'boolean') throw new AdminHttpError(502)
  return { rows: readRows(data, parse), total: meta.total_items, pages: meta.total_pages, previous: meta.has_prev, next: meta.has_next }
}

export function readIssue(error: unknown) {
  return error instanceof AdminHttpError && error.status === 403 ? 'forbidden' : 'unavailable'
}

export function pageQuery(page: number, perPage = 20) {
  return new URLSearchParams({ page: String(page), per_page: String(perPage) })
}
