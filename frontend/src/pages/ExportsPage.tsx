import { Download } from 'lucide-react'
import { exportUrl } from '../api/client'

export function ExportsPage() {
  const items = [
    { label: 'Excel workbook (5 sheets + formulas)', href: exportUrl('/exports/workbook.xlsx') },
    { label: 'Segment CSV (current filters via Segment Explorer)', href: exportUrl('/segments/export.csv?outcome=funded_loans') },
    { label: 'Markdown decision brief', href: exportUrl('/exports/brief.md') },
    { label: 'Offline HTML dashboard', href: exportUrl('/exports/dashboard.html') },
  ]

  return (
    <div className="space-y-6">
      <header>
        <h2 className="text-2xl font-semibold">Exports</h2>
        <p className="text-sm text-slate-600">Download artifacts for analyst workflows</p>
      </header>
      <ul className="space-y-3">
        {items.map((item) => (
          <li key={item.href}>
            <a
              className="flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-4 py-3 text-sm hover:border-navy hover:shadow-sm"
              href={item.href}
              download
            >
              <Download size={16} className="text-navy" />
              {item.label}
            </a>
          </li>
        ))}
      </ul>
    </div>
  )
}