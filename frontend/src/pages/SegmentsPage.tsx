import { useQuery } from '@tanstack/react-query'
import {
  createColumnHelper,
  flexRender,
  getCoreRowModel,
  getSortedRowModel,
  useReactTable,
  type SortingState,
} from '@tanstack/react-table'
import { RotateCcw, X } from 'lucide-react'
import { useMemo, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { exportUrl, fetchSegmentDetail, fetchSegments, type SegmentRow } from '../api/client'
import { useAppPreferences } from '../context/AppPreferences'
import { ErrorPanel, LoadingPanel } from '../components/StatePanels'

const RISKS = ['LOW', 'MEDIUM', 'HIGH']
const WAVES = [2, 3]

export function SegmentsPage() {
  const { outcome } = useAppPreferences()
  const [searchParams, setSearchParams] = useSearchParams()
  const [sorting, setSorting] = useState<SortingState>([])
  const [drawer, setDrawer] = useState<SegmentRow | null>(null)

  const riskFilter = searchParams.getAll('risk')
  const waveFilter = searchParams.getAll('wave').map(Number).filter(Boolean)
  const outcomeParam = (searchParams.get('outcome') as typeof outcome) || outcome

  const params = useMemo(() => {
    const p = new URLSearchParams()
    p.set('outcome', outcomeParam)
    riskFilter.forEach((r) => p.append('risk', r))
    waveFilter.forEach((w) => p.append('wave', String(w)))
    return p
  }, [outcomeParam, riskFilter, waveFilter])

  const query = useQuery({ queryKey: ['segments', params.toString()], queryFn: () => fetchSegments(params) })
  const detail = useQuery({
    queryKey: ['segment-detail', drawer?.risk, drawer?.wave, outcomeParam],
    queryFn: () => fetchSegmentDetail(drawer!.risk, drawer!.wave, outcomeParam),
    enabled: !!drawer,
  })

  const columnHelper = createColumnHelper<SegmentRow>()
  const columns = useMemo(
    () => [
      columnHelper.accessor('risk', { header: 'Risk' }),
      columnHelper.accessor('wave', { header: 'Wave' }),
      columnHelper.accessor('mailed_one', { header: 'Assigned (1)', cell: (c) => c.getValue().toLocaleString() }),
      columnHelper.accessor('mailed_four', { header: 'Assigned (4)', cell: (c) => c.getValue().toLocaleString() }),
      columnHelper.accessor('rate_one', {
        header: 'Rate (1)',
        cell: (c) => (c.getValue() != null ? `${(100 * c.getValue()!).toFixed(2)}%` : '—'),
      }),
      columnHelper.accessor('rate_four', {
        header: 'Rate (4)',
        cell: (c) => (c.getValue() != null ? `${(100 * c.getValue()!).toFixed(2)}%` : '—'),
      }),
      columnHelper.accessor('rate_diff', {
        header: 'Diff',
        cell: (c) => (c.getValue() != null ? `${(100 * c.getValue()!).toFixed(2)} pp` : '—'),
      }),
      columnHelper.accessor('contribution_per_1000', {
        header: 'Contribution / 1k',
        cell: (c) => (c.getValue() != null ? c.getValue()!.toFixed(3) : '—'),
      }),
    ],
    [columnHelper],
  )

  const table = useReactTable({
    data: query.data?.rows ?? [],
    columns,
    state: { sorting },
    onSortingChange: setSorting,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
  })

  function toggleRisk(risk: string) {
    const next = new URLSearchParams(searchParams)
    if (riskFilter.includes(risk)) {
      next.delete('risk', risk)
    } else {
      next.append('risk', risk)
    }
    setSearchParams(next)
  }

  function toggleWave(wave: number) {
    const next = new URLSearchParams(searchParams)
    const waves = next.getAll('wave')
    if (waves.includes(String(wave))) {
      next.delete('wave', String(wave))
    } else {
      next.append('wave', String(wave))
    }
    setSearchParams(next)
  }

  function resetFilters() {
    setSearchParams(new URLSearchParams({ outcome: outcomeParam }))
  }

  if (query.isLoading) return <LoadingPanel />
  if (query.isError || !query.data) return <ErrorPanel message={(query.error as Error).message} />

  return (
    <div className="space-y-4">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2 className="text-2xl font-semibold">Segment Explorer</h2>
          <p className="text-sm text-slate-600">
            Full-study adjusted reference: {query.data.full_study_reference.effect_per_1000.toFixed(2)} per 1,000
          </p>
        </div>
        <a
          className="rounded border border-slate-300 bg-white px-3 py-2 text-sm hover:bg-slate-50"
          href={exportUrl(`/segments/export.csv?${params.toString()}`)}
          download
        >
          Export visible CSV
        </a>
      </header>

      <div className="flex flex-wrap items-center gap-2 rounded-lg border border-slate-200 bg-white p-3">
        <span className="text-xs font-medium text-slate-500">Risk</span>
        {RISKS.map((r) => (
          <button
            key={r}
            type="button"
            className={`rounded px-2 py-1 text-sm ${riskFilter.includes(r) ? 'bg-navy text-white' : 'bg-slate-100'}`}
            onClick={() => toggleRisk(r)}
          >
            {r}
          </button>
        ))}
        <span className="ml-2 text-xs font-medium text-slate-500">Wave</span>
        {WAVES.map((w) => (
          <button
            key={w}
            type="button"
            className={`rounded px-2 py-1 text-sm ${waveFilter.includes(w) ? 'bg-navy text-white' : 'bg-slate-100'}`}
            onClick={() => toggleWave(w)}
          >
            {w}
          </button>
        ))}
        <button type="button" className="ml-auto inline-flex items-center gap-1 text-sm text-slate-600" onClick={resetFilters}>
          <RotateCcw size={14} /> Reset
        </button>
      </div>

      <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white">
        <table className="min-w-full text-sm">
          <thead className="bg-slate-50 text-left text-xs uppercase text-slate-500">
            {table.getHeaderGroups().map((hg) => (
              <tr key={hg.id}>
                {hg.headers.map((h) => (
                  <th key={h.id} className="cursor-pointer px-3 py-2" onClick={h.column.getToggleSortingHandler()}>
                    {flexRender(h.column.columnDef.header, h.getContext())}
                  </th>
                ))}
              </tr>
            ))}
          </thead>
          <tbody>
            {table.getRowModel().rows.map((row) => (
              <tr
                key={row.id}
                className="cursor-pointer border-t hover:bg-slate-50"
                onClick={() => setDrawer(row.original)}
              >
                {row.getVisibleCells().map((cell) => (
                  <td key={cell.id} className="tabular-nums px-3 py-2 text-right first:text-left">
                    {flexRender(cell.column.columnDef.cell, cell.getContext())}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {query.data.contribution_sum_per_1000 != null && (
        <p className="text-sm text-slate-600">
          Sum of segment contributions: {query.data.contribution_sum_per_1000.toFixed(2)} (full study)
        </p>
      )}

      {drawer && (
        <aside className="fixed inset-y-0 right-0 z-20 w-full max-w-md border-l border-slate-200 bg-white p-6 shadow-xl">
          <button type="button" className="float-right" aria-label="Close" onClick={() => setDrawer(null)}>
            <X size={18} />
          </button>
          <h3 className="text-lg font-semibold">
            {drawer.risk} · wave {drawer.wave}
          </h3>
          {detail.isLoading && <p className="mt-4 text-sm">Loading calculation…</p>}
          {detail.data && (
            <div className="mt-4 space-y-2 text-sm text-slate-700">
              <p>{detail.data.worked_calculation.rate_one_formula}</p>
              <p>{detail.data.worked_calculation.rate_four_formula}</p>
              <p className="font-medium">{detail.data.worked_calculation.diff_per_1000_formula}</p>
            </div>
          )}
        </aside>
      )}
    </div>
  )
}
