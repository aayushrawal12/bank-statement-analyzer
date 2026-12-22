import { useEffect, useState } from 'react'
import { getTokens, setTokens } from './api'

// Logged-in state shared across the app via a window event (no extra library needed).
export function useAuth() {
  const [loggedIn, setLoggedIn] = useState(() => Boolean(getTokens()))

  useEffect(() => {
    const update = () => setLoggedIn(Boolean(getTokens()))
    window.addEventListener('auth-changed', update)
    window.addEventListener('storage', update) // login/logout in another tab
    return () => {
      window.removeEventListener('auth-changed', update)
      window.removeEventListener('storage', update)
    }
  }, [])

  return { loggedIn, logout: () => setTokens(null) }
}
