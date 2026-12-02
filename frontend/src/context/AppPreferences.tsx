import { createContext, useContext, useMemo, useState, type ReactNode } from 'react'
import type { Mode, Outcome } from '../api/client'

interface Prefs {
  outcome: Outcome
  mode: Mode
  setOutcome: (o: Outcome) => void
  setMode: (m: Mode) => void
}

const AppPreferencesContext = createContext<Prefs | null>(null)

export function AppPreferencesProvider({ children }: { children: ReactNode }) {
  const [outcome, setOutcome] = useState<Outcome>('funded_loans')
  const [mode, setMode] = useState<Mode>('adjusted')
  const value = useMemo(() => ({ outcome, mode, setOutcome, setMode }), [outcome, mode])
  return <AppPreferencesContext.Provider value={value}>{children}</AppPreferencesContext.Provider>
}

export function useAppPreferences() {
  const ctx = useContext(AppPreferencesContext)
  if (!ctx) throw new Error('AppPreferencesProvider required')
  return ctx
}