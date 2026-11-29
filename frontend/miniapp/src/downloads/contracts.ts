import type { Branding } from '../appearance/branding'

export type Session = { token: string; expires_at: string }
export type Appearance = Branding & { has_logo: boolean }
export type Source = 'youtube' | 'soundcloud' | 'pinterest'
export type Hit = { title: string; url: string; artist: string | null; duration_seconds: number | null }
export type OutputFormat = 'original' | 'audio' | 'v360' | 'v480' | 'v720' | 'v1080' | 'a128' | 'a192' | 'a320'
export type FormatInspection = {
  choices: OutputFormat[]
  resolutions: number[]
  status: 'available' | 'undisclosed' | 'unavailable'
}
export type FormatPreference = { output_format: OutputFormat; choices: OutputFormat[] }
export type Membership = {
  allowed: boolean
  missing: { title: string; url: string; banner_url: string | null }[]
  unavailable: boolean
}
export type Admission = { id: number | null; accepted: number; rejected: number; membership: Membership | null }
export type Delivery = {
  status: 'waiting' | 'sending' | 'sent' | 'partial' | 'empty' | 'failed' | 'unknown'
  ready: number
  total: number
  job_ids: number[]
}
export type Progress = {
  id: number
  status: 'ready' | 'running' | 'unknown' | 'stored' | 'partial' | 'failed' | 'cancelled'
  position: number | null
  complete_in: number | null
}
