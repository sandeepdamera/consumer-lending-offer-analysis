import ReactECharts from 'echarts-for-react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import {
  calculatePilot,
  calculateSampleSize,
  createScenario,
  duplicateScenario,
  fetchScenarios,
  fetchSensitivity,
} from '../api/client'
import { ErrorPanel, LoadingPanel } from '../components/StatePanels'

const DEFAULTS = {
  offer_volume: 50000,
  contribution_per_loan: 120,
  loss_per_collection: 800,
  rollout_cost: 25000,
}

export function PilotPage() {
  const [tab, setTab] = useState<'economics' | 'sample'>('economics')
  const [inputs, setInputs] = useState(DEFAULTS)
  const [name, setName] = useState('Baseline pilot')
  const [compareIds, setCompareIds] = useState<number[]>([])
  const qc = useQueryClient()

  const pilot = useMutation({ mutationFn: () => calculatePilot(inputs) })
  const sensitivity = useQuery({
    queryKey: ['sensitivity', inputs],
    queryFn: () => fetchSensitivity(inputs),
    enabled: tab === 'economics',
  })
  const scenarios = useQuery({ queryKey: ['scenarios'], queryFn: fetchScenarios })

  const [sampleForm, setSampleForm] = useState({
    baseline_rate: 0.072,
    absolute_lift: 0.0063,
    lift_unit: 'proportion',
    baseline_unit: 'proportion',
    alpha: 0.05,
    power: 0.8,
  })
  const sample = useMutation({
    mutationFn: () => calculateSampleSize({ ...sampleForm, lift_unit: sampleForm.lift_unit }),
  })

  async function saveScenario() {
    await createScenario({ name, notes: '', ...inputs })
    qc.invalidateQueries({ queryKey: ['scenarios'] })
  }

  function applyCell(contrib: number, loss: number) {
    setInputs((prev) => ({ ...prev, contribution_per_loan: contrib, loss_per_collection: loss }))
    pilot.mutate()
  }

  if (!pilot.data && !pilot.isPending && tab === 'economics') {
    pilot.mutate()
  }

  return (
    <div className="space-y-4">
      <header>
        <h2 className="text-2xl font-semibold">Pilot Studio</h2>
        <p className="text-sm text-slate-600">Turn historical estimates into rollout decisions (assumptions vs projections)</p>
      </header>

      <div className="flex gap-2">
        {(['economics', 'sample'] as const).map((t) => (
          <button
            key={t}
            type="button"
            className={`rounded px-3 py-2 text-sm ${tab === t ? 'bg-navy text-white' : 'bg-white border'}`}
            onClick={() => setTab(t)}
          >
            {t === 'economics' ? 'Pilot Economics' : 'Sample Size'}
          </button>
        ))}
      </div>

      {tab === 'economics' && (
        <div className="grid gap-4 lg:grid-cols-2">
          <section className="rounded-lg border bg-white p-4 shadow-sm space-y-3">
            <h3 className="font-medium">Assumptions</h3>
            {(
              [
                ['offer_volume', 'Offer volume'],
                ['contribution_per_loan', 'Contribution per funded loan ($)'],
                ['loss_per_collection', 'Incremental loss per collections event ($)'],
                ['rollout_cost', 'Fixed rollout cost ($)'],
              ] as const
            ).map(([field, label]) => (
              <label key={field} className="block text-sm" htmlFor={field}>
                <span className="text-slate-600">{label}</span>
                <input
                  id={field}
                  type="number"
                  className="mt-1 w-full rounded border px-2 py-1 tabular-nums"
                  value={inputs[field]}
                  onChange={(e) => setInputs({ ...inputs, [field]: Number(e.target.value) })}
                  onBlur={() => pilot.mutate()}
                />
              </label>
            ))}
            <button type="button" className="rounded bg-navy px-3 py-2 text-sm text-white" onClick={() => pilot.mutate()}>
              Recalculate projection
            </button>
          </section>

          <section className="rounded-lg border bg-white p-4 shadow-sm">
            {pilot.isPending && <LoadingPanel label="Calculating…" />}
            {pilot.isError && <ErrorPanel message={(pilot.error as Error).message} />}
            {pilot.data && (
              <div className="space-y-2 text-sm">
                <p className="text-xs uppercase text-slate-500">Projections</p>
                <p className="tabular-nums text-2xl font-semibold">
                  Net contribution: ${pilot.data.projections.net_contribution.toLocaleString(undefined, { maximumFractionDigits: 0 })}
                </p>
                <p>Break-even rollout cost: ${pilot.data.projections.break_even_rollout_cost.toLocaleString()}</p>
                <p className="text-slate-600">{pilot.data.worked_calculation.net_contribution}</p>
              </div>
            )}
          </section>

          <section className="lg:col-span-2 rounded-lg border bg-white p-4 shadow-sm">
            <h3 className="font-medium">Sensitivity (scenario ranges — not statistical CIs)</h3>
            {sensitivity.data && (
              <>
                <ReactECharts
                  style={{ height: 320 }}
                  onEvents={{
                    click: (p: { data?: [number, number, number] }) => {
                      if (p.data) {
                        const [lossIdx, contribIdx] = [p.data[1], p.data[0]]
                        const grid = sensitivity.data.grid
                        const cell = grid[lossIdx]?.[contribIdx]
                        if (cell) applyCell(cell.contribution_per_loan, cell.loss_per_collection)
                      }
                    },
                  }}
                  option={heatOption(sensitivity.data)}
                />
              </>
            )}
          </section>

          <section className="lg:col-span-2 rounded-lg border bg-white p-4 shadow-sm">
            <h3 className="font-medium">Saved scenarios</h3>
            <div className="mt-2 flex flex-wrap gap-2">
              <input className="rounded border px-2 py-1 text-sm" value={name} onChange={(e) => setName(e.target.value)} />
              <button type="button" className="rounded border px-3 py-1 text-sm" onClick={saveScenario}>
                Save
              </button>
            </div>
            {scenarios.isLoading && <p className="mt-2 text-sm">Loading…</p>}
            {scenarios.data && (
              <ul className="mt-3 space-y-2 text-sm">
                {scenarios.data.map((s) => (
                  <li key={s.id} className="flex flex-wrap items-center gap-2 rounded bg-slate-50 p-2">
                    <span className="font-medium">{s.name}</span>
                    <span className="text-slate-500">
                      vol {s.offer_volume} · rollout ${s.rollout_cost}
                    </span>
                    <button
                      type="button"
                      className="text-layoutOne"
                      onClick={async () => {
                        await duplicateScenario(s.id)
                        qc.invalidateQueries({ queryKey: ['scenarios'] })
                      }}
                    >
                      Duplicate
                    </button>
                    <button
                      type="button"
                      className="text-slate-600"
                      onClick={() =>
                        setCompareIds((prev) =>
                          prev.includes(s.id) ? prev.filter((id) => id !== s.id) : [...prev, s.id].slice(-2),
                        )
                      }
                    >
                      {compareIds.includes(s.id) ? 'In compare' : 'Compare'}
                    </button>
                  </li>
                ))}
              </ul>
            )}
            {compareIds.length === 2 && scenarios.data && (
              <ComparePanel scenarios={scenarios.data.filter((s) => compareIds.includes(s.id))} />
            )}
          </section>
        </div>
      )}

      {tab === 'sample' && (
        <section className="rounded-lg border bg-white p-4 shadow-sm space-y-3 max-w-xl">
          <p className="text-sm text-slate-600">
            Primary outcome: funding per assigned offer. Lift is an absolute proportion (not relative %).
          </p>
          {Object.entries(sampleForm).map(([key, val]) =>
            key.endsWith('_unit') ? null : (
              <label key={key} className="block text-sm">
                {key}
                <input
                  type="number"
                  step="any"
                  className="mt-1 w-full rounded border px-2 py-1"
                  value={val as number}
                  onChange={(e) => setSampleForm({ ...sampleForm, [key]: Number(e.target.value) })}
                />
              </label>
            ),
          )}
          <button type="button" className="rounded bg-navy px-3 py-2 text-sm text-white" onClick={() => sample.mutate()}>
            Calculate sample size
          </button>
          {sample.data && (
            <div className="text-sm space-y-1">
              <p className="tabular-nums text-lg font-semibold">
                Total offers needed: {sample.data.total_offers.toLocaleString()}
              </p>
              <p>Per arm: {sample.data.required_per_arm.toLocaleString()}</p>
              <p>If lift halved: {sample.data.half_lift_comparison.total_offers.toLocaleString()} total</p>
              <p className="text-slate-600">{sample.data.endpoint_note}</p>
            </div>
          )}
        </section>
      )}
    </div>
  )
}

function heatOption(data: { contribution_values?: number[]; loss_values?: number[]; grid: { net_contribution: number }[][] }) {
  const contrib = data.contribution_values ?? [80, 100, 120, 140, 160]
  const loss = data.loss_values ?? [400, 600, 800, 1000, 1200]
  const points: [number, number, number][] = []
  data.grid.forEach((row, yi) => {
    row.forEach((cell, xi) => points.push([xi, yi, Math.round(cell.net_contribution)]))
  })
  return {
    tooltip: { position: 'top' },
    grid: { left: 80, right: 20, bottom: 60, top: 20 },
    xAxis: { type: 'category', data: contrib.map((c) => `$${c}`), name: 'Contribution / loan' },
    yAxis: { type: 'category', data: loss.map((l) => `$${l}`), name: 'Loss / event' },
    visualMap: { min: Math.min(...points.map((p) => p[2])), max: Math.max(...points.map((p) => p[2])), calculable: true, orient: 'horizontal', left: 'center', bottom: 0 },
    series: [{ type: 'heatmap', data: points, emphasis: { itemStyle: { shadowBlur: 10 } } }],
  }
}

function ComparePanel({ scenarios }: { scenarios: { name: string; contribution_per_loan: number; loss_per_collection: number; rollout_cost: number }[] }) {
  if (scenarios.length !== 2) return null
  const [a, b] = scenarios
  const fields: (keyof typeof a)[] = ['contribution_per_loan', 'loss_per_collection', 'rollout_cost']
  return (
    <div className="mt-4 rounded border border-dashed p-3 text-sm">
      <p className="font-medium">Scenario comparison</p>
      <ul className="mt-2 space-y-1">
        {fields.map((f) => (
          <li key={f}>
            {f}: {a[f]} vs {b[f]}
            {a[f] !== b[f] && <span className="text-amber-700"> ← assumption driving difference</span>}
          </li>
        ))}
      </ul>
    </div>
  )
}