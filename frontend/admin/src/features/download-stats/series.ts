import { periods } from './api'
import type { StatsPoint, StatsRange } from './api'

export const outcomes = ['stored', 'partial', 'failed'] as const

export function timeSlots(points: readonly StatsPoint[], range: StatsRange) {
  const step = periods[range.period].bucket === 'hour' ? 3_600_000 : 86_400_000
  const start = Math.floor(range.from.getTime() / step) * step
  const count = Math.ceil((range.to.getTime() - start) / step)
  const slots = Array.from({ length: count }, (_, offset) => ({
    at: start + offset * step, stored: 0, partial: 0, failed: 0, bytes: 0,
  }))
  for (const point of points) {
    const slot = slots[(Date.parse(point.at) - start) / step]
    if (!slot) continue
    for (const key of outcomes) slot[key] += point[key]
    slot.bytes += point.bytes
  }
  return slots
}

export function bySource(points: readonly StatsPoint[]) {
  const sources = new Map<string | null, { channel: string | null; stored: number; partial: number; failed: number; bytes: number; files: number }>()
  for (const point of points) {
    const row = sources.get(point.channel) ?? { channel: point.channel, stored: 0, partial: 0, failed: 0, bytes: 0, files: 0 }
    for (const key of outcomes) row[key] += point[key]
    row.bytes += point.bytes
    row.files += point.files
    sources.set(point.channel, row)
  }
  return [...sources.values()].sort((left, right) => right.bytes - left.bytes)
}
