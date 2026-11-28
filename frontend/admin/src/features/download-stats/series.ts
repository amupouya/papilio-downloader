import { periods } from './api'
import type { StatsPoint, StatsRange } from './api'

export const outcomes = ['stored', 'partial', 'failed'] as const

export function timeSlots(points: readonly StatsPoint[], range: StatsRange) {
  const step = periods[range.period].bucket === 'hour' ? 3_600_000 : 86_400_000
  const start = Math.floor(range.from.getTime() / step) * step
  const count = Math.ceil((range.to.getTime() - start) / step)
  const slots = Array.from({ length: count }, (_, offset) => ({
    at: start + offset * step, observed: false, stored: 0, partial: 0, failed: 0, bytes: 0,
  }))
  for (const point of points) {
    const slot = slots[(Date.parse(point.at) - start) / step]
    if (!slot) continue
    slot.observed = true
    for (const key of outcomes) slot[key] += point[key]
    slot.bytes += point.bytes
  }
  return slots
}
