import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { Layout } from './components/Layout'
import { AppPreferencesProvider } from './context/AppPreferences'
import { ExportsPage } from './pages/ExportsPage'
import { OverviewPage } from './pages/OverviewPage'
import { PilotPage } from './pages/PilotPage'
import { SegmentsPage } from './pages/SegmentsPage'

const queryClient = new QueryClient()

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AppPreferencesProvider>
        <BrowserRouter>
          <Routes>
            <Route element={<Layout />}>
              <Route index element={<OverviewPage />} />
              <Route path="segments" element={<SegmentsPage />} />
              <Route path="pilot" element={<PilotPage />} />
              <Route path="exports" element={<ExportsPage />} />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Route>
          </Routes>
        </BrowserRouter>
      </AppPreferencesProvider>
    </QueryClientProvider>
  )
}