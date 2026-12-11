import type { ReactNode } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { getRole, getToken } from './api'
import type { Role } from './api'
import Driver from './pages/Driver'
import Login from './pages/Login'
import Owner from './pages/Owner'
import Signup from './pages/Signup'

function homeFor(role: Role | null) {
  if (!getToken() || !role) return '/login'
  return role === 'owner' ? '/owner' : '/driver'
}

function RequireRole({ role, children }: { role: Role; children: ReactNode }) {
  const current = getRole()
  if (!getToken() || !current) return <Navigate to="/login" replace />
  if (current !== role) return <Navigate to={homeFor(current)} replace />
  return children
}

function GuestOnly({ children }: { children: ReactNode }) {
  if (getToken() && getRole()) return <Navigate to={homeFor(getRole())} replace />
  return children
}

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<GuestOnly><Login /></GuestOnly>} />
        <Route path="/signup" element={<GuestOnly><Signup /></GuestOnly>} />
        <Route path="/owner" element={<RequireRole role="owner"><Owner /></RequireRole>} />
        <Route path="/driver" element={<RequireRole role="driver"><Driver /></RequireRole>} />
        <Route path="*" element={<Navigate to={homeFor(getRole())} replace />} />
      </Routes>
    </BrowserRouter>
  )
}

export default App
