import ReactECharts from 'echarts-for-react'
import { useQuery } from '@tanstack/react-query'
import { Info, Table2 } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { fetchDecomposition, fetchOverview, type Outcome } from '../api/client'
import { useAppPreferences } from '../context/AppPreferences'
import { ErrorPanel, LoadingPanel } from '../components/StatePanels'

const LAYOUT_COLORS: Record<number, string> = { 1: '#1d4ed8', 4: '#b45309' }

export function OverviewPage() {
  const { outcome, mode, setOutcome, setMode } = useAppPreferences()
  const [showData, setShowData] = useState(false)
  const query = useQuery({
    queryKey: ['overview', outcome, mode],
    queryFn: () => fetchOverview(outcome, mode),
  })
  const decomp = useQuery({
    queryKey: ['decomp', outcome],
    queryFn: () => fetchDecomposition(outcome),
    enabled: showData && mode === 'adjusted',
  })

  if (query.isLoading) return <LoadingPanel />
  if (query.isError || !query.data) return <ErrorPanel message={(query.error as Error).message} />

  const data = query.data
  const ymax = Math.max(...data.layout_rates.map((r) => r.rate_pct)) * 1.25

  const chartOption = {
    aria: { enabled: true, decal: { show: true } },
    tooltip: { trigger: 'axis' },
    xAxis: { type: 'category', data: data.layout_rates.map((r) => r.label) },
    yAxis: {
      type: 'value',
      name: 'Rate per assigned offer',
      min: 0,
      max: ymax,
      axisLabel: { formatter: '{value}%' },
    },
    series: [
      {
        type: 'bar',
        data: data.layout_rates.map((r) => ({
          value: r.rate_pct,
          itemStyle: { color: LAYOUT_COLORS[r.example_count] },
        })),
      },
    ],
  }

  return (
    <div className="space-y-6">
      <header>
        <h2 className="text-2xl font-semibold text-slate-900">Which offer layout funded more loans?</h2>
        <p className="mt-1 text-sm text-slate-600">
          {data.eligible_offers.toLocaleString()} eligible offers with a disclosed rate
        </p>
      </header>

      <div className="flex flex-wrap items-center gap-3" role="toolbar" aria-label="Comparison controls">
        <ToggleGroup
          label="Outcome"
          value={outcome}
          options={[
            ['applications', 'Applications'],
            ['funded_loans', 'Funded loans'],
          ]}
          onChange={(v) => setOutcome(v as Outcome)}
        />
        <ToggleGroup
          label="Estimate"
          value={mode}
          options={[
            ['raw', 'Raw'],
            ['adjusted', 'Risk-adjusted'],
          ]}
          onChange={(v) => setMode(v as 'raw' | 'adjusted')}
        />
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <section className="lg:col-span-2 rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex flex-wrap items-start justify-between gap-2">
            <div>
              <p className="text-xs font-medium uppercase tracking-wide text-slate-500">Main comparison</p>
              <p className="tabular-nums text-3xl font-semibold">
                {data.difference_per_1000 >= 0 ? '+' : ''}
                {data.difference_per_1000.toFixed(2)}
                <span className="text-base font-normal text-slate-500"> per 1,000 offers</span>
              </p>
              {mode === 'adjusted' && data.confidence_interval_per_1000 && (
                <p className="tabular-nums text-sm text-slate-600">
                  95% interval (adjusted): {data.confidence_interval_per_1000.low.toFixed(2)} to{' '}
                  {data.confidence_interval_per_1000.high.toFixed(2)}
                </p>
              )}
              {mode === 'raw' && (
                <p className="text-sm text-amber-800">Raw comparison has no risk-adjusted confidence interval.</p>
              )}
            </div>
            <button
              type="button"
              className="inline-flex items-center gap-1 rounded border border-slate-300 px-2 py-1 text-sm hover:bg-slate-50"
              onClick={() => setShowData((s) => !s)}
            >
              <Table2 size={14} /> View underlying data
            </button>
          </div>
          <p className="mt-2 text-sm text-slate-600">{data.interpretation}</p>
          <div className="mt-4" role="img" aria-label="Bar chart comparing layout rates">
            <ReactECharts option={chartOption} style={{ height: 280 }} opts={{ renderer: 'svg' }} />
          </div>
          {showData && mode === 'raw' && data.underlying_counts && (
            <UnderlyingRaw counts={data.underlying_counts} rates={data.layout_rates} />
          )}
          {showData && mode === 'adjusted' && decomp.data && (
            <p className="mt-4 text-sm text-slate-700">
              Weighted rates: one-example {decomp.data.weighted_one_rate.toFixed(4)}; four-example{' '}
              {decomp.data.weighted_four_rate.toFixed(4)}.
            </p>
          )}
        </section>

        <section className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
          <p className="text-xs font-medium uppercase tracking-wide text-slate-500">Customer risk mix</p>
          <RiskChart distribution={data.risk_distribution} />
          <ul className="mt-3 space-y-1 text-sm">
            {data.risk_distribution.map((row) => (
              <li key={row.risk}>
                <Link
                  className="text-layoutOne hover:underline"
                  to={`/segments?risk=${encodeURIComponent(row.risk)}&outcome=${outcome}`}
                >
                  {row.risk} risk segment
                </Link>
              </li>
            ))}
          </ul>
        </section>
      </div>

      <section className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
        <h3 className="flex items-center gap-2 font-medium">
          <Info size={16} className="text-slate-500" />
          Collections (separate follow-up)
        </h3>
        <p className="mt-1 text-sm text-slate-600">{data.collections.period}</p>
        <p className="tabular-nums mt-2 text-sm">
          Adjusted difference: {data.collections.effect_per_1000.toFixed(2)} events per 1,000 (95% CI{' '}
          {data.collections.ci95_low_per_1000.toFixed(2)} – {data.collections.ci95_high_per_1000.toFixed(2)})
        </p>
        <p className="mt-2 text-sm text-slate-700">{data.collections.profitability_note}</p>
      </section>
    </div>
  )
}

function ToggleGroup({
  label,
  value,
  options,
  onChange,
}: {
  label: string
  value: string
  options: [string, string][]
  onChange: (v: string) => void
}) {
  return (
    <fieldset className="rounded-lg border border-slate-200 bg-white px-3 py-2">
      <legend className="px-1 text-xs text-slate-500">{label}</legend>
      <div className="flex gap-1">
        {options.map(([v, text]) => (
          <button
            key={v}
            type="button"
            className={`rounded px-2 py-1 text-sm ${
              value === v ? 'bg-navy text-white' : 'text-slate-700 hover:bg-slate-100'
            }`}
            aria-pressed={value === v}
            onClick={() => onChange(v)}
          >
            {text}
          </button>
        ))}
      </div>
    </fieldset>
  )
}

function UnderlyingRaw({
  counts,
  rates,
}: {
  counts: Record<number, { mailed: number; events: number }>
  rates: { example_count: number; label: string; rate: number }[]
}) {
  return (
    <table className="mt-3 w-full text-sm">
      <thead>
        <tr className="text-left text-slate-500">
          <th>Layout</th>
          <th className="text-right">Events</th>
          <th className="text-right">Assigned offers</th>
          <th className="text-right">Rate</th>
        </tr>
      </thead>
      <tbody>
        {rates.map((r) => (
          <tr key={r.example_count}>
            <td>{r.label}</td>
            <td className="tabular-nums text-right">{counts[r.example_count].events}</td>
            <td className="tabular-nums text-right">{counts[r.example_count].mailed}</td>
            <td className="tabular-nums text-right">{(100 * r.rate).toFixed(2)}%</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

function RiskChart({
  distribution,
}: {
  distribution: { risk: string; one_example_mailed: number; four_examples_mailed: number }[]
}) {
  const option = {
    tooltip: { trigger: 'axis' },
    legend: { data: ['One example', 'Four examples'] },
    xAxis: { type: 'category', data: distribution.map((d) => d.risk) },
    yAxis: { type: 'value', name: 'Mailed offers' },
    series: [
      {
        name: 'One example',
        type: 'bar',
        stack: 'risk',
        itemStyle: { color: '#1d4ed8' },
        data: distribution.map((d) => d.one_example_mailed),
      },
      {
        name: 'Four examples',
        type: 'bar',
        stack: 'risk',
        itemStyle: { color: '#b45309' },
        data: distribution.map((d) => d.four_examples_mailed),
      },
    ],
  }
  return <ReactECharts option={option} style={{ height: 220 }} opts={{ renderer: 'svg' }} />
}