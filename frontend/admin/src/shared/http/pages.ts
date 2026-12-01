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

type Choice = { id: string | number | boolean; label: string }
type ChoiceGroup = { key: string; options: readonly Choice[] }

export type Page<T> = {
  rows: readonly T[]
  total: number
  pages: number
  previous: boolean
  next: boolean
  filters?: readonly ChoiceGroup[]
}

export function readPage<T>({ data, meta }: AdminResponse, parse: (row: unknown) => T): Page<T> {
  const pager = isRecord(meta) ? meta.pager : undefined
  if (!isRecord(pager) || !isCount(pager.total_items) || !isCount(pager.total_pages)
    || typeof pager.has_prev !== 'boolean' || typeof pager.has_next !== 'boolean'
    || !isRecord(meta) || !Array.isArray(meta.filters)) throw new AdminHttpError(502)
  const filters = meta.filters.flatMap((filter): ChoiceGroup[] => {
    if (!isRecord(filter) || typeof filter.key !== 'string'
      || (filter.type !== 'radio' && filter.type !== 'checkbox')
      || !Array.isArray(filter.options)) return []
    const options = filter.options.map((option): Choice => {
      if (!isRecord(option) || typeof option.label !== 'string'
        || (typeof option.id !== 'string' && typeof option.id !== 'boolean' && !isCount(option.id))) {
        throw new AdminHttpError(502)
      }
      return { id: option.id, label: option.label }
    })
    return [{ key: filter.key, options }]
  })
  return {
    rows: readRows(data, parse), total: pager.total_items, pages: pager.total_pages,
    previous: pager.has_prev, next: pager.has_next, filters,
  }
}

export function pageChoices<T>(page: Page<T> | undefined, key: string): readonly Choice[] {
  return page?.filters?.find(filter => filter.key === key)?.options ?? []
}

export function readIssue(error: unknown) {
  return error instanceof AdminHttpError && error.status === 403 ? 'forbidden' : 'unavailable'
}

export function pageQuery(page: number, perPage = 20) {
  return new URLSearchParams({ page: String(page), per_page: String(perPage) })
}
