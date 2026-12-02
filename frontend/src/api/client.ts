const BASE = '/api'

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { Accept: 'application/json', ...(init?.headers ?? {}) },
    ...init,
  })
  if (!res.ok) {
    const text = await res.text()
    throw new Error(text || res.statusText)
  }
  if (res.status === 204) return undefined as T
  return res.json() as Promise<T>
}

export type Outcome = 'applications' | 'funded_loans' | 'collection_events'
export type Mode = 'raw' | 'adjusted'

export interface OverviewResponse {
  eligible_offers: number
  outcome: Outcome
  outcome_label: string
  mode: Mode
  layout_rates: { example_count: number; label: string; rate: number; rate_pct: number }[]
  difference_per_1000: number
  confidence_interval_per_1000: { low: number; high: number } | null
  underlying_counts: Record<number, { mailed: number; events: number }> | null
  interpretation: string
  collections: {
    effect_per_1000: number
    ci95_low_per_1000: number
    ci95_high_per_1000: number
    profitability_note: string
    period: string
  }
  risk_distribution: { risk: string; one_example_mailed: number; four_examples_mailed: number }[]
}

export function fetchOverview(outcome: Outcome, mode: Mode) {
  return request<OverviewResponse>(`/overview?outcome=${outcome}&mode=${mode}`)
}

export interface DecompositionResponse {
  weighted_one_rate: number
  weighted_four_rate: number
}

export function fetchDecomposition(outcome: Outcome) {
  return request<DecompositionResponse>(`/overview/decomposition?outcome=${outcome}`)
}

export interface SampleSizeResponse {
  total_offers: number
  required_per_arm: number
  endpoint_note: string
  half_lift_comparison: { total_offers: number }
}

export interface SegmentDetailResponse {
  worked_calculation: {
    rate_one_formula: string
    rate_four_formula: string
    diff_per_1000_formula: string
  }
}

export interface SegmentRow {
  risk: string
  wave: number
  mailed_one: number
  mailed_four: number
  events_one: number
  events_four: number
  rate_one: number | null
  rate_four: number | null
  rate_diff: number | null
  population_weight: number
  contribution_per_1000: number | null
}

export function fetchSegments(params: URLSearchParams) {
  return request<{ rows: SegmentRow[]; full_study_reference: { effect_per_1000: number }; contribution_sum_per_1000: number | null }>(
    `/segments?${params.toString()}`,
  )
}

export function fetchSegmentDetail(risk: string, wave: number, outcome: Outcome) {
  return request<SegmentDetailResponse>(`/segments/${encodeURIComponent(risk)}/${wave}?outcome=${outcome}`)
}

export interface PilotResult {
  projections: { net_contribution: number; break_even_rollout_cost: number; additional_fundings: number }
  worked_calculation: Record<string, string>
  historical_estimates: { funding_diff_per_1000: number }
}

export function calculatePilot(body: Record<string, number>) {
  return request<PilotResult>('/pilot/calculate', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
}

export function fetchSensitivity(body: Record<string, number>) {
  return request<{
    contribution_values: number[]
    loss_values: number[]
    grid: { contribution_per_loan: number; loss_per_collection: number; net_contribution: number }[][]
  }>('/pilot/sensitivity', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
}

export interface Scenario {
  id: number
  name: string
  offer_volume: number
  contribution_per_loan: number
  loss_per_collection: number
  rollout_cost: number
  notes?: string
}

export function fetchScenarios() {
  return request<Scenario[]>('/scenarios')
}

export function createScenario(body: Omit<Scenario, 'id'>) {
  return request<Scenario>('/scenarios', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
}

export function duplicateScenario(id: number, name?: string) {
  return request<Scenario>(`/scenarios/${id}/duplicate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name }),
  })
}

export function calculateSampleSize(body: Record<string, unknown>) {
  return request<SampleSizeResponse>('/sample-size', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
}

export function exportUrl(path: string) {
  return `${BASE}${path}`
}