import { BarChart3, Download, FlaskConical, LayoutGrid } from 'lucide-react'
import { NavLink, Outlet } from 'react-router-dom'

const NAV = [
  { to: '/', label: 'Overview', icon: LayoutGrid },
  { to: '/segments', label: 'Segment Explorer', icon: BarChart3 },
  { to: '/pilot', label: 'Pilot Studio', icon: FlaskConical },
  { to: '/exports', label: 'Exports', icon: Download },
]

export function Layout() {
  return (
    <div className="flex min-h-screen">
      <nav
        className="flex w-56 shrink-0 flex-col bg-navy px-4 py-6 text-slate-100"
        aria-label="Primary"
      >
        <p className="text-xs font-semibold uppercase tracking-widest text-slate-400">Lending Offer</p>
        <h1 className="mt-1 text-lg font-semibold leading-tight">Analytics</h1>
        <p className="mt-2 text-xs text-slate-400">Bertrand et al. offer experiment</p>
        <ul className="mt-8 space-y-1">
          {NAV.map(({ to, label, icon: Icon }) => (
            <li key={to}>
              <NavLink
                to={to}
                end={to === '/'}
                className={({ isActive }) =>
                  `flex items-center gap-2 rounded-md px-3 py-2 text-sm transition ${
                    isActive ? 'bg-navy-light text-white' : 'text-slate-300 hover:bg-navy-light/60'
                  }`
                }
              >
                <Icon size={16} aria-hidden />
                {label}
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>
      <main className="min-w-0 flex-1 p-4 md:p-8">
        <Outlet />
      </main>
    </div>
  )
}