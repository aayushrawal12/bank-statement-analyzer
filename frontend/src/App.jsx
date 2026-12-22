import { Link, NavLink, Route, Routes, useNavigate } from 'react-router-dom'
import { useAuth } from './lib/useAuth'
import AnalysisPage from './pages/AnalysisPage'
import AuthPage from './pages/AuthPage'
import HistoryPage from './pages/HistoryPage'
import HomePage from './pages/HomePage'

function NavBar() {
  const { loggedIn, logout } = useAuth()
  const navigate = useNavigate()
  const linkClass = ({ isActive }) => `px-3 py-1.5 rounded-md text-sm ${isActive ? 'bg-teal-50 text-teal-800' : 'text-slate-600 hover:text-slate-900'}`

  return (
    <header className="border-b border-slate-200 bg-white">
      <nav className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3">
        <Link to="/" className="flex items-center gap-2 font-semibold text-slate-900">
          <img src="/favicon.svg" alt="" className="h-7 w-7" />
          <span className="hidden sm:inline">Bank Statement Analyzer</span>
        </Link>
        <div className="flex items-center gap-1">
          <NavLink to="/" end className={linkClass}>Analyze</NavLink>
          {loggedIn ? (
            <>
              <NavLink to="/history" className={linkClass}>My analyses</NavLink>
              <button onClick={() => { logout(); navigate('/') }} className="px-3 py-1.5 text-sm text-slate-600 hover:text-slate-900">
                Log out
              </button>
            </>
          ) : (
            <NavLink to="/login" className={linkClass}>Log in</NavLink>
          )}
        </div>
      </nav>
    </header>
  )
}

export default function App() {
  return (
    <div className="min-h-screen">
      <NavBar />
      <main className="mx-auto max-w-6xl px-4 py-8">
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/login" element={<AuthPage mode="login" />} />
          <Route path="/signup" element={<AuthPage mode="signup" />} />
          <Route path="/history" element={<HistoryPage />} />
          <Route path="/samples/:sampleId" element={<AnalysisPage />} />
          <Route path="/analyses/:analysisId" element={<AnalysisPage />} />
          <Route path="*" element={<p className="text-slate-500">Page not found. <Link to="/" className="text-teal-700 underline">Go home</Link></p>} />
        </Routes>
      </main>
      <footer className="py-8 text-center text-xs text-slate-400">
        Personal project · sample statements are synthetic · eligibility is an illustrative estimate, not a lending decision
      </footer>
    </div>
  )
}
